from atlas.tools import criar_registro


def test_busca_encontra_politica_de_reembolso(settings):
    r = criar_registro(settings).executar("buscar_documentos", {"consulta": "prazo de reembolso"})
    assert not r.erro
    assert "politicas" in r.conteudo and "7 dias" in r.conteudo


def test_ler_documento_bloqueia_path_traversal(settings):
    r = criar_registro(settings).executar("ler_documento", {"doc_id": "../../.env"})
    assert r.erro and "não existe" in r.conteudo


def test_sql_so_aceita_select(settings):
    reg = criar_registro(settings)
    for sql in ["DROP TABLE vendas", "SELECT 1; DELETE FROM vendas", "WITH x AS (SELECT 1) REPLACE INTO vendas VALUES (1)"]:
        r = reg.executar("consultar_vendas", {"sql": sql})
        assert r.erro and "Recusado" in r.conteudo, sql   # recusa é erro: o modelo vê is_error
    ok = reg.executar("consultar_vendas", {"sql": "SELECT ROUND(SUM(total),2) FROM vendas WHERE data LIKE '2026-03%'"})
    assert "178415.0" in ok.conteudo


def test_sql_aceita_a_funcao_replace(settings):
    r = criar_registro(settings).executar(
        "consultar_vendas", {"sql": "SELECT DISTINCT replace(loja, 'Loja ', '') FROM vendas ORDER BY 1 LIMIT 1"})
    assert not r.erro and "Recusado" not in r.conteudo, r.conteudo


def test_calculadora_e_segura(settings):
    reg = criar_registro(settings)
    assert "11.13" in reg.executar("calcular", {"expressao": "(178415-160545.5)/160545.5*100"}).conteudo
    assert reg.executar("calcular", {"expressao": "(10 + 5) * 2"}).conteudo.endswith("= 30")
    perigo = reg.executar("calcular", {"expressao": "__import__('os').system('ls')"})
    assert perigo.erro
    # Expoente gigante viraria um travamento: a calculadora recusa.
    assert reg.executar("calcular", {"expressao": "9**9**9"}).erro


def test_argumentos_invalidos_viram_erro_legivel(settings):
    r = criar_registro(settings).executar("buscar_documentos", {"limite": 99})
    assert r.erro and "Argumentos inválidos" in r.conteudo


def test_ferramenta_inexistente(settings):
    r = criar_registro(settings).executar("apagar_tudo", {})
    assert r.erro and "não existe" in r.conteudo


def test_schemas_em_ordem_estavel(settings):
    nomes = [s["name"] for s in criar_registro(settings).schemas()]
    assert nomes == sorted(nomes)
    assert all("input_schema" in s and "description" in s for s in criar_registro(settings).schemas())
