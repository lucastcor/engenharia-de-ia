"""Testes do mini-projeto de MLOps. Rodam offline, em segundos, com os dados do Café Aurora."""

import pandas as pd
import pytest
from fastapi.testclient import TestClient

import dados
import monitorar
import pipeline
import qualidade
import servir
import treinar


@pytest.fixture(scope="module")
def bruto():
    return dados.carregar()


@pytest.fixture(scope="module")
def partes(bruto):
    return dados.separar(dados.montar_atributos(bruto))


@pytest.fixture(scope="module")
def modelo(partes):
    return treinar.treinar_modelo(partes[0], arvores=50)


def test_dados_reais_passam_na_validacao(bruto):
    assert dados.validar(bruto) == []


def test_validacao_aponta_cada_problema(bruto):
    assert dados.validar(bruto.drop(columns=["loja"])) == ["colunas ausentes: ['loja']"]
    ruim = bruto.copy()
    ruim.loc[0, "quantidade"] = -3
    ruim.loc[1, "loja"] = "Loja Lua"
    ruim = ruim[ruim["data"] != "2026-03-10"]
    assert dados.validar(ruim) == ["quantidade fora da faixa 1–500", "lojas desconhecidas: ['Loja Lua']",
                                   "faltam 3 pares (dia, loja) no período"]


def test_atributos_nao_usam_o_proprio_dia(bruto):
    atributos = dados.montar_atributos(bruto)
    assert len(atributos) == 459 and not atributos.isna().any().any()       # (181 - 28) dias × 3 lojas
    centro = atributos[atributos["loja"] == "Loja Centro"].set_index("data")
    diario = bruto[bruto["loja"] == "Loja Centro"].groupby("data")["quantidade"].sum()
    dia = pd.Timestamp("2026-03-15")
    assert centro.loc[dia, "lag_7"] == diario[dia - pd.Timedelta(days=7)]
    assert centro.loc[dia, "media_7"] == pytest.approx(diario[dia - pd.Timedelta(days=7):dia - pd.Timedelta(days=1)].mean())


def test_separacao_respeita_o_tempo(partes):
    treino, validacao, teste = partes
    assert treino["data"].max() < validacao["data"].min() <= validacao["data"].max() < teste["data"].min()
    assert (len(treino), len(validacao), len(teste)) == (276, 93, 90)


def test_modelo_bate_a_regra_simples(modelo, partes):
    _, _, teste = partes
    assert treinar.erro_medio(modelo, teste) < treinar.erro_da_regra_simples(teste)


def test_laudo_de_qualidade(modelo, partes):
    laudo = qualidade.testes_de_qualidade(modelo, partes[2])
    assert [t.nome for t in laudo] == ["bate a regra simples", "erro parecido entre as lojas",
                                       "previsões dentro do possível", "domingo vende menos"]
    assert all(t.passou for t in laudo), [t.detalhe for t in laudo if not t.passou]
    por_loja = qualidade.erro_por_grupo(modelo, partes[2])
    assert set(por_loja.by_group.index) == set(dados.LOJAS) and 0 < por_loja.ratio() <= 1


def test_psi_distingue_igual_de_diferente(partes):
    treino = partes[0]
    assert monitorar.psi(treino["lag_7"], treino["lag_7"]) == 0
    assert monitorar.psi(treino["lag_7"], treino["lag_7"] * 1.5) > 0.25          # tudo 50% maior: drift
    tabela = monitorar.drift_por_coluna(treino, treino.assign(lag_7=treino["lag_7"] * 1.5), ["lag_7", "media_7"])
    assert tabela.to_dict("records") == [{"coluna": "lag_7", "psi": tabela.loc[0, "psi"], "drift": True},
                                         {"coluna": "media_7", "psi": 0.0, "drift": False}]


def test_api_de_previsao(modelo, bruto):
    api = TestClient(servir.criar_app(modelo, bruto, versao="teste"))
    assert api.get("/saude").json() == {"status": "ok", "versao_do_modelo": "teste"}
    r = api.post("/prever", json={"loja": "Loja Praia", "dia": "2026-06-14"}).json()       # um domingo
    util = api.post("/prever", json={"loja": "Loja Praia", "dia": "2026-06-15"}).json()
    assert 40 < r["unidades_previstas"] < util["unidades_previstas"] < 160
    assert api.post("/prever", json={"loja": "Loja Lua", "dia": "2026-06-14"}).status_code == 404
    assert api.post("/prever", json={"loja": "Loja Praia", "dia": "2026-01-05"}).status_code == 422


def test_pipeline_aprova_e_reprova(tmp_path, bruto):
    r = pipeline.treino_continuo()
    assert r["aprovado"] and r["motivos"] == []
    r = pipeline.treino_continuo(mae_do_campeao=1.0)                      # um campeão imbatível
    assert not r["aprovado"] and r["motivos"][0].startswith("pior que o campeão")

    quebrado = tmp_path / "vendas.csv"
    bruto.assign(quantidade=-1).to_csv(quebrado, index=False)
    with pytest.raises(ValueError, match="Dados reprovados"):
        pipeline.treino_continuo(csv=quebrado)


def test_mlflow_registra_promove_e_carrega(tmp_path, monkeypatch, partes):
    monkeypatch.setattr(treinar, "AQUI", tmp_path)
    monkeypatch.setattr(treinar, "configurar_mlflow", lambda pasta=tmp_path: _mlflow_em(pasta))
    monkeypatch.chdir(tmp_path)
    treinar.main(["--arvores", "20"])
    treinar.main(["--arvores", "20", "--profundidade", "5"])
    treinar.promover(1)
    campeao = treinar.carregar_campeao()
    assert len(campeao.predict(partes[2][dados.ATRIBUTOS])) == 90


def _mlflow_em(pasta):
    import mlflow

    mlflow.set_tracking_uri(f"sqlite:///{pasta / 'mlflow.db'}")
    mlflow.set_experiment("demanda")
