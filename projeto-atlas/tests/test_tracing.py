import json
from datetime import datetime
from types import SimpleNamespace

from atlas import tracing
from atlas.llm import anotar_uso
from atlas.tracing import Tracer


def test_anotar_uso_guarda_escrita_de_cache_e_motivo_de_parada():
    resposta = SimpleNamespace(model="claude-opus-5-5", stop_reason="max_tokens", usage=SimpleNamespace(
        input_tokens=100, output_tokens=10, cache_read_input_tokens=0, cache_creation_input_tokens=2000))
    tracer = Tracer()
    with tracer.span("llm", "agente") as span:
        anotar_uso(span, "claude-opus-5-5", resposta)
    assert span.atributos["cache_criado"] == 2000
    assert span.atributos["stop_reason"] == "max_tokens"
    assert tracer.resumo()["tokens_cache_criados"] == 2000


def test_registro_e_arquivo_usam_a_mesma_hora(tmp_path, monkeypatch):
    horas = iter([datetime(2026, 12, 8, 23, 59, 59), datetime(2026, 12, 9, 0, 0, 0)])

    class RelogioNaMeiaNoite:          # cada chamada a now() anda um pouco: a segunda já é outro dia
        @staticmethod
        def now():
            return next(horas)

    monkeypatch.setattr(tracing, "datetime", RelogioNaMeiaNoite)
    tracer = Tracer(tmp_path)
    with tracer.span("ferramenta", "calcular"):
        pass
    [arquivo] = tmp_path.glob("*.jsonl")
    registro = json.loads(arquivo.read_text(encoding="utf-8"))
    assert arquivo.stem == registro["quando"][:10] == "2026-12-08"
