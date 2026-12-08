from dataclasses import replace

from atlas import versao


def test_manifesto_junta_tudo_o_que_muda_o_comportamento(settings, tmp_path):
    m = versao.manifesto(settings, raiz=tmp_path)             # pasta sem git e sem uv.lock
    assert m["codigo"] is None and m["dependencias"] is None
    assert m["prompts"] == {"sistema": "1.3", "roteador": "1.0", "planejador": "1.0", "critico": "1.2"}
    assert m["modelos"]["principal"] == "claude-opus-5-5" and len(m["ferramentas"]) == 12

    (tmp_path / "uv.lock").write_text("anthropic==2.18.0\n", encoding="utf-8")
    assert versao.manifesto(settings, raiz=tmp_path)["dependencias"] is not None


def test_identificador_muda_quando_qualquer_parte_muda(settings, tmp_path):
    antes = versao.manifesto(settings, raiz=tmp_path)
    igual = versao.manifesto(settings, raiz=tmp_path)
    depois = versao.manifesto(replace(settings, modelo="claude-sonnet-5-5", max_passos=8), raiz=tmp_path)
    assert versao.identificador(antes) == versao.identificador(igual) != versao.identificador(depois)
    assert versao.diferencas(antes, depois) == [
        "limites.max_passos: 12 -> 8",
        "modelos.principal: claude-opus-5-5 -> claude-sonnet-5-5",
    ]
