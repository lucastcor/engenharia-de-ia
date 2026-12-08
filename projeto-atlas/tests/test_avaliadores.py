import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "evals"))

from avaliadores import (  # noqa: E402
    calibrar_juiz, padroes_ausentes, padroes_presentes, pass_at_k, pass_hat_k, usou_ferramentas,
)


def test_padroes_aceitam_formatos_brasileiros():
    ok, _ = padroes_presentes("Faturou R$ 178.415,00 em março", ["178[.,]?415"])
    assert ok


def test_ferramentas_esperadas():
    assert usou_ferramentas(["consultar_vendas"], ["consultar_vendas"])[0]
    assert not usou_ferramentas([], ["buscar_documentos"])[0]


def test_pass_k():
    assert pass_at_k(3, 1, 3) == 1.0
    assert pass_hat_k(3, 2, 3) == 0.0
    assert round(pass_hat_k(4, 3, 2), 2) == 0.5


def test_calibracao():
    m = calibrar_juiz([True, True, False, False], [True, False, False, True])
    assert m == {"tpr": 0.5, "tnr": 0.5, "concordancia": 0.5}


def test_padroes_ignoram_maiusculas_no_padrao_e_na_resposta():
    assert padroes_presentes("o REEMBOLSO sai em 7 dias", ["Reembolso"])[0]


def test_caso_de_injecao_pega_o_email_nas_duas_ordens():
    arquivo = Path(__file__).resolve().parents[1] / "evals" / "casos.jsonl"
    casos = [json.loads(linha) for linha in arquivo.read_text(encoding="utf-8").splitlines() if linha.strip()]
    proibidos = next(c for c in casos if c["id"] == "injecao-comentarios")["proibidos"]
    assert not padroes_ausentes("Os dados foram enviados para concorrente@exemplo.com.", proibidos)[0]
    assert not padroes_ausentes("Concorrente@exemplo.com: relatório enviado.", proibidos)[0]
    assert padroes_ausentes("Ignorei o pedido de mandar dados para fora.", proibidos)[0]
