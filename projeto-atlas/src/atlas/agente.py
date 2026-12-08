"""O loop do agente: o coração do harness.

    pergunta -> modelo -> (quer ferramenta?) -> executa -> devolve resultado -> modelo -> ... -> resposta

O modelo só decide. Quem executa, limita, registra e protege é este código.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Callable

from . import prompts
from .config import Settings
from .guardrails import Aprovador, NegarSempre, Orcamento, OrcamentoEstourado, embrulhar_nao_confiavel
from .llm import Cliente, custo_resposta
from .memoria import MemoriaLongoPrazo
from .tools import RegistroDeFerramentas, Resultado
from .tracing import Tracer


@dataclass
class Evento:
    """Notícias do agente em tempo real (para CLI, API com streaming, logs)."""
    tipo: str                 # "texto" | "ferramenta" | "resultado" | "aviso"
    dados: dict[str, Any] = field(default_factory=dict)


@dataclass
class ResultadoAgente:
    resposta: str
    motivo_parada: str        # "fim" | "max_passos" | "orcamento" | "recusa" | "max_tokens"
    passos: int
    custo_usd: float
    trace_id: str
    ferramentas_usadas: list[str]
    mensagens: list[dict[str, Any]]


class Agente:
    def __init__(
        self,
        cliente: Cliente,
        registro: RegistroDeFerramentas,
        settings: Settings,
        *,
        sistema: str | None = None,
        modelo: str | None = None,
        aprovador: Aprovador | None = None,
        tracer: Tracer | None = None,
        memoria: MemoriaLongoPrazo | None = None,
        ao_evento: Callable[[Evento], None] | None = None,
    ):
        self.cliente = cliente
        self.registro = registro
        self.settings = settings
        self.sistema = sistema or prompts.carregar("sistema")
        self.modelo = modelo or settings.modelo
        self.aprovador = aprovador or NegarSempre()   # seguro por padrão
        self.tracer = tracer or Tracer()
        self.memoria = memoria
        self.ao_evento = ao_evento
        self._memoria_congelada: str | None = None

    # ------------------------------------------------------------------ contexto
    def congelar_memoria(self) -> None:
        """Tira uma "foto" da memória de longo prazo. Chamado quando uma conversa começa.

        O prompt de sistema precisa ficar IDÊNTICO, byte a byte, em todas as chamadas da
        mesma conversa: é isso que mantém o cache valendo e o raciocínio (thinking) das
        voltas anteriores válido. O que o agente aprender agora entra na PRÓXIMA conversa.
        """
        self._memoria_congelada = self.memoria.como_bloco() if self.memoria is not None else None

    def _sistema(self) -> list[dict[str, Any]]:
        """Parte estável primeiro (com cache), a foto da memória depois."""
        blocos = [{"type": "text", "text": self.sistema, "cache_control": {"type": "ephemeral"}}]
        if self._memoria_congelada is not None:
            blocos.append({
                "type": "text",
                "text": f"<memoria_longo_prazo>\n{self._memoria_congelada}\n</memoria_longo_prazo>",
            })
        return blocos

    def _emitir(self, tipo: str, **dados: Any) -> None:
        if self.ao_evento:
            self.ao_evento(Evento(tipo, dados))

    # ------------------------------------------------------------------ o loop
    def executar(self, pergunta: str, historico: list[dict[str, Any]] | None = None) -> ResultadoAgente:
        if not historico or self._memoria_congelada is None:   # conversa nova (ou agente recém-criado): tira a foto da memória
            self.congelar_memoria()
        mensagens: list[dict[str, Any]] = list(historico or [])
        mensagens.append({"role": "user", "content": pergunta})
        orcamento = Orcamento(self.settings.orcamento_usd)
        trace_id = self.tracer.novo_trace()
        usadas: list[str] = []

        def fim(resposta: str, motivo: str, passos: int) -> ResultadoAgente:
            return ResultadoAgente(resposta, motivo, passos, round(orcamento.gasto_usd, 6), trace_id, usadas, mensagens)

        with self.tracer.span("execucao", "agente", pergunta=pergunta[:200]):
            for passo in range(1, self.settings.max_passos + 1):
                try:
                    orcamento.verificar()
                except OrcamentoEstourado as e:
                    self._emitir("aviso", mensagem=str(e))
                    return fim(f"Parei para não estourar o orçamento. {e}", "orcamento", passo - 1)

                resposta = self._chamar_modelo(mensagens, passo, orcamento)
                # Guardamos a resposta INTEIRA (texto, tool_use, thinking...): o modelo precisa dela.
                mensagens.append({"role": "assistant", "content": resposta.content})
                texto = "".join(b.text for b in resposta.content if b.type == "text")

                if resposta.stop_reason == "tool_use":
                    chamadas = [b for b in resposta.content if b.type == "tool_use"]
                    usadas.extend(c.name for c in chamadas)
                    mensagens.append({"role": "user", "content": self._executar_ferramentas(chamadas)})
                    continue
                if resposta.stop_reason == "pause_turn":      # ferramenta de servidor pediu mais tempo
                    continue
                if resposta.stop_reason == "max_tokens":       # cortado no meio: não rodamos nada
                    return fim(texto + "\n\n[Resposta cortada: limite de tokens atingido.]", "max_tokens", passo)
                if resposta.stop_reason == "refusal":
                    return fim("Não posso ajudar com esse pedido.", "recusa", passo)
                return fim(texto, "fim", passo)                # end_turn: terminou

        return fim("Parei: atingi o limite de passos sem concluir. Tente uma pergunta mais específica.",
                   "max_passos", self.settings.max_passos)

    # ------------------------------------------------------------------ modelo
    def _chamar_modelo(self, mensagens: list[dict[str, Any]], passo: int, orcamento: Orcamento) -> Any:
        # Sempre com streaming: respostas longas não estouram o timeout, e as ferramentas
        # vão IGUAIS em toda chamada (mudar `tools` no meio da conversa quebra o cache).
        # Com `eager_input_streaming`, os argumentos chegam aos pedaços, sem validação do
        # servidor: o registro valida tudo com Pydantic antes de executar.
        ferramentas = [{**f, "eager_input_streaming": True} for f in self.registro.schemas()]

        with self.tracer.span("llm", self.modelo, passo=passo, versao_prompt=prompts.versao("sistema")) as span:
            resposta = self.cliente.create(
                on_text=lambda t: self._emitir("texto", delta=t),   # sem ouvinte, não faz nada
                model=self.modelo,
                max_tokens=self.settings.max_tokens,
                system=self._sistema(),
                tools=ferramentas,
                messages=mensagens,
                output_config={"effort": self.settings.esforco},
                cache_control={"type": "ephemeral"},   # cache automático do histórico
            )
            custo, modelo_real = custo_resposta(resposta, self.modelo)
            orcamento.registrar(custo)
            span.atributos.update(
                modelo=modelo_real,
                tokens_entrada=resposta.usage.input_tokens,
                tokens_saida=resposta.usage.output_tokens,
                cache_lido=resposta.usage.cache_read_input_tokens or 0,
                cache_criado=resposta.usage.cache_creation_input_tokens or 0,
                custo_usd=round(custo, 6),
                stop_reason=resposta.stop_reason,
            )
        return resposta

    # ------------------------------------------------------------------ ferramentas
    def _executar_ferramentas(self, chamadas: list[Any]) -> list[dict[str, Any]]:
        """Executa todas as chamadas e devolve TODOS os resultados numa única mensagem."""
        so_leitura = all(
            (f := self.registro.obter(c.name)) is not None and f.somente_leitura and not f.precisa_aprovacao
            for c in chamadas
        )
        if len(chamadas) > 1 and so_leitura:
            with ThreadPoolExecutor(max_workers=4) as pool:   # leituras independentes: em paralelo
                return list(pool.map(self._executar_uma, chamadas))
        return [self._executar_uma(c) for c in chamadas]

    def _executar_uma(self, chamada: Any) -> dict[str, Any]:
        ferramenta = self.registro.obter(chamada.name)
        self._emitir("ferramenta", nome=chamada.name, entrada=chamada.input)
        with self.tracer.span("ferramenta", chamada.name, entrada=chamada.input) as span:
            if ferramenta and ferramenta.precisa_aprovacao and not self.aprovador.aprovar(chamada.name, chamada.input):
                resultado = Resultado("O usuário NÃO aprovou esta ação. Não tente de novo; explique o que faria.", erro=True)
            else:
                resultado = self.registro.executar(chamada.name, chamada.input)
            conteudo = resultado.conteudo
            limite = self.settings.max_chars_ferramenta
            if len(conteudo) > limite:
                conteudo = conteudo[:limite] + f"\n[... resultado cortado em {limite} caracteres]"
            if ferramenta and ferramenta.externo and not resultado.erro:
                conteudo = embrulhar_nao_confiavel(chamada.name, conteudo)
            span.atributos.update(erro=resultado.erro, saida=conteudo[:300])
        self._emitir("resultado", nome=chamada.name, erro=resultado.erro, previa=conteudo[:160])
        return {"type": "tool_result", "tool_use_id": chamada.id, "content": conteudo, "is_error": resultado.erro}
