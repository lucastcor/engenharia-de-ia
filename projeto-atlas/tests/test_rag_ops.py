"""Busca vetorial, pipeline de ingestão, cache semântico e avaliação da busca. Tudo offline."""

import json
import sys

from atlas.cache_semantico import CacheSemantico
from atlas.config import RAIZ
from atlas.ingestao import sincronizar
from atlas.vetores import ColecaoEmMemoria, cosseno, embutir

sys.path.insert(0, str(RAIZ / "evals"))
import avaliar_busca  # noqa: E402


def test_embedding_de_estudo_aproxima_palavras_parecidas_mas_nao_sinonimos():
    reembolso, reembolsado = embutir("reembolso"), embutir("posso ser reembolsado?")
    assert abs(cosseno(reembolso, reembolso) - 1) < 1e-9
    assert cosseno(reembolso, reembolsado) > 0.5
    assert cosseno(reembolso, embutir("devolução")) < 0.2       # sinônimo: só um modelo de embeddings resolve
    assert embutir("") == [0.0] * 512


def test_colecao_busca_filtra_e_nao_duplica():
    c = ColecaoEmMemoria()
    c.upsert(ids=["a", "b"], documents=["política de reembolso", "horário de domingo"],
             metadatas=[{"doc_id": "politicas"}, {"doc_id": "horarios"}])
    c.upsert(ids=["a"], documents=["política de reembolso em 7 dias"], metadatas=[{"doc_id": "politicas"}])
    assert c.count() == 2
    r = c.query(query_texts=["reembolsos"], n_results=1)
    assert r["ids"] == [["a"]] and r["distances"][0][0] < 0.6
    assert c.query(query_texts=["reembolsos"], n_results=1, where={"doc_id": "horarios"})["ids"] == [["b"]]
    c.delete(where={"doc_id": "politicas"})
    assert c.get()["ids"] == ["b"]


def test_ingestao_incremental(tmp_path):
    pasta, manifesto, colecao = tmp_path / "docs", tmp_path / "manifesto.json", ColecaoEmMemoria()
    pasta.mkdir()
    (pasta / "politicas.md").write_text("# Políticas\n\n## Reembolso\nAté 7 dias.\n\n## Wi-Fi\nDuas horas.\n", encoding="utf-8")
    (pasta / "lojas.md").write_text("# Lojas\n\n## Loja Centro\n40 lugares.\n", encoding="utf-8")

    r = sincronizar(pasta, colecao, manifesto)
    assert r.novos == ["lojas", "politicas"] and r.trechos_gravados == 3 and colecao.count() == 3

    r = sincronizar(pasta, colecao, manifesto)                       # nada mudou: nada é regravado
    assert r.inalterados == ["lojas", "politicas"] and r.trechos_gravados == 0

    (pasta / "politicas.md").write_text("# Políticas\n\n## Reembolso\nAté 30 dias.\n", encoding="utf-8")
    (pasta / "lojas.md").unlink()
    r = sincronizar(pasta, colecao, manifesto)
    assert (r.alterados, r.removidos) == (["politicas"], ["lojas"])
    assert colecao.get()["documents"] == ["Reembolso\nAté 30 dias."]   # a seção Wi-Fi antiga saiu junto
    assert list(json.loads(manifesto.read_text(encoding="utf-8"))) == ["politicas"]


def test_cache_semantico_acerta_perguntas_parecidas_e_respeita_as_travas():
    agora = [1000.0]
    cache = CacheSemantico(ColecaoEmMemoria(), limiar=0.85, validade_s=60, relogio=lambda: agora[0])
    assert cache.buscar("Qual o horário de funcionamento aos domingos?") is None
    cache.guardar("Qual o horário de funcionamento aos domingos?", "Das 8h às 14h.")

    assert cache.buscar("qual horário de funcionamento no domingo") == "Das 8h às 14h."   # parecida: acerta
    assert cache.buscar("Qual o faturamento de março?") is None                           # outro assunto
    assert cache.buscar("Qual o horário de funcionamento aos domingos?", escopo="outro-time") is None
    assert cache.taxa_de_acerto == 0.25

    agora[0] += 61                                                                         # venceu a validade
    assert cache.buscar("Qual o horário de funcionamento aos domingos?") is None
    assert cache.colecao.count() == 0


def test_limiar_alto_separa_perguntas_quase_iguais():
    cache = CacheSemantico(ColecaoEmMemoria(), limiar=0.92)
    cache.guardar("Qual foi o faturamento de março?", "R$ 178.415,00")
    assert cache.buscar("Qual foi o faturamento de maio?") is None      # uma palavra muda a resposta inteira
    assert cache.buscar("Qual foi o faturamento de março?") == "R$ 178.415,00"


def test_metricas_da_busca():
    posicoes = [1, 2, None, 4]
    assert avaliar_busca.recall_em_k(posicoes, 1) == 0.25
    assert avaliar_busca.recall_em_k(posicoes, 3) == 0.5
    assert avaliar_busca.mrr(posicoes) == (1 + 1 / 2 + 1 / 4) / 4
    assert avaliar_busca.combinar(["a", "b", "c"], ["b", "c", "d"]) == ["b", "c", "a", "d"]


def test_busca_do_atlas_passa_no_portao():
    casos = [json.loads(linha) for linha in (RAIZ / "evals" / "casos_busca.jsonl").read_text(encoding="utf-8").splitlines()]
    buscas = avaliar_busca.montar_buscas(RAIZ / "data" / "docs")
    recall = {nome: avaliar_busca.recall_em_k(avaliar_busca.avaliar(busca, casos), 3) for nome, busca in buscas.items()}
    assert recall["bm25"] >= 0.85 and recall["hibrida"] >= recall["bm25"]
