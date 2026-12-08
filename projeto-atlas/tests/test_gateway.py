from datetime import date

from conftest import ClienteFalso, texto
from fastapi.testclient import TestClient

from atlas.cache_semantico import CacheSemantico
from atlas.gateway import Time, criar_gateway
from atlas.vetores import ColecaoEmMemoria

TIMES = {"chave-vendas": Time("vendas", cota_usd_dia=0.01, apelidos=("rapido", "capaz")),
         "chave-rh": Time("rh", cota_usd_dia=5.0, apelidos=("rapido",))}
ROTAS = {"rapido": ["claude-haiku-5-5"], "capaz": ["claude-opus-5-5", "claude-sonnet-5-5"]}
PEDIDO = {"modelo": "capaz", "mensagens": [{"role": "user", "content": "Qual o horário de domingo?"}]}


def gateway(respostas, **kw):
    cliente = ClienteFalso(respostas)
    return TestClient(criar_gateway(cliente, TIMES, ROTAS, hoje=lambda: date(2026, 12, 8), **kw)), cliente


def test_chave_e_permissao():
    api, cliente = gateway([])
    assert api.post("/v1/mensagens", json=PEDIDO, headers={"x-chave-gateway": "inventada"}).status_code == 401
    assert api.post("/v1/mensagens", json=PEDIDO, headers={"x-chave-gateway": "chave-rh"}).status_code == 403
    assert api.post("/v1/mensagens", json=PEDIDO).status_code == 422          # sem o cabeçalho da chave
    assert cliente.chamadas == []                                             # nada chegou ao provedor


def test_contabiliza_uso_e_barra_quem_estoura_a_cota():
    api, _ = gateway([texto("Das 8h às 14h."), texto("nunca chega")])
    chave = {"x-chave-gateway": "chave-vendas"}
    r = api.post("/v1/mensagens", json=PEDIDO, headers=chave).json()
    assert r["texto"] == "Das 8h às 14h." and r["modelo"] == "claude-opus-5-5" and r["custo_usd"] == 0.006

    uso = api.get("/v1/uso", headers=chave).json()["2026-12-08"]
    assert uso == {"pedidos": 1, "tokens_entrada": 1000, "tokens_saida": 100, "custo_usd": 0.006, "fallbacks": 0}
    assert api.get("/v1/uso", headers={"x-chave-gateway": "chave-rh"}).json() == {}   # cada time vê só o seu

    # A cota do time é US$ 0,01 por dia: o 2º pedido ainda passa (gasto 0,006), o 3º não.
    assert api.post("/v1/mensagens", json=PEDIDO, headers=chave).status_code == 200
    assert api.post("/v1/mensagens", json=PEDIDO, headers=chave).status_code == 429


def test_fallback_tenta_o_proximo_modelo():
    class ClienteInstavel(ClienteFalso):
        def create(self, **params):
            if params["model"] == "claude-opus-5-5":
                raise TimeoutError("provedor fora do ar")
            return super().create(**params)

    cliente = ClienteInstavel([texto("Resposta do reserva.")])
    api = TestClient(criar_gateway(cliente, TIMES, ROTAS))
    r = api.post("/v1/mensagens", json=PEDIDO, headers={"x-chave-gateway": "chave-vendas"}).json()
    assert r["texto"] == "Resposta do reserva." and cliente.chamadas[0]["model"] == "claude-sonnet-5-5"
    uso = next(iter(api.get("/v1/uso", headers={"x-chave-gateway": "chave-vendas"}).json().values()))
    assert uso["fallbacks"] == 1

    api = TestClient(criar_gateway(ClienteInstavel([]), TIMES, {"capaz": ["claude-opus-5-5"], "rapido": []}))
    assert api.post("/v1/mensagens", json=PEDIDO, headers={"x-chave-gateway": "chave-vendas"}).status_code == 502


def test_cache_semantico_no_gateway():
    cache = CacheSemantico(ColecaoEmMemoria(), limiar=0.85)
    api, cliente = gateway([texto("Das 8h às 14h.")], cache=cache)
    chave = {"x-chave-gateway": "chave-vendas"}
    api.post("/v1/mensagens", json=PEDIDO, headers=chave)
    parecida = {**PEDIDO, "mensagens": [{"role": "user", "content": "qual horário no domingo?"}]}
    r = api.post("/v1/mensagens", json=parecida, headers=chave).json()
    assert r["do_cache"] and r["texto"] == "Das 8h às 14h." and r["custo_usd"] == 0
    assert len(cliente.chamadas) == 1                                         # a 2ª nem chegou ao modelo
    assert api.get("/v1/uso", headers=chave).json()["2026-12-08"]["respostas_do_cache"] == 1
