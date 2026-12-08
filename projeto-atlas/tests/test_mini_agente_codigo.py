"""O mini agente de código (exemplos/08) não pode entregar a chave da API ao código que ele roda."""

import importlib.util
from pathlib import Path

import pytest

ARQUIVO = Path(__file__).parents[1] / "exemplos" / "08_mini_agente_codigo.py"


@pytest.fixture
def mini(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("mini_agente_codigo", ARQUIVO)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)                    # só define as funções: o loop fica em main()
    monkeypatch.setattr(modulo, "SANDBOX", tmp_path)
    monkeypatch.setattr(modulo, "aprovar", lambda acao: True)
    return modulo


def test_codigo_rodado_nao_ve_a_chave(mini, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-chave-de-teste")
    monkeypatch.setenv("SENHA_DO_BANCO", "segredo-de-teste")
    programa = "import os; print(os.environ.get('ANTHROPIC_API_KEY'), os.environ.get('SENHA_DO_BANCO'))"
    saida = mini.rodar_python({"argumentos": ["-c", programa]})
    assert saida == "código de saída 0\nNone None\n"


def test_codigo_rodado_continua_funcionando(mini):
    (mini.SANDBOX / "conta.py").write_text("print(2 + 3)", encoding="utf-8")
    assert mini.rodar_python({"argumentos": ["conta.py"]}) == "código de saída 0\n5\n"
