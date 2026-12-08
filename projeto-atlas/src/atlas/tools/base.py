"""Infraestrutura de ferramentas: definição, registro e execução segura.

Uma ferramenta = nome + descrição + schema de entrada + função Python.
O modelo só vê nome, descrição e schema. Quem executa é sempre o nosso código.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable

from pydantic import BaseModel, ValidationError


@dataclass(frozen=True)
class Ferramenta:
    nome: str
    descricao: str
    Entrada: type[BaseModel]          # modelo Pydantic dos argumentos
    funcao: Callable[..., str]
    precisa_aprovacao: bool = False   # ação com efeito colateral? pede OK humano
    somente_leitura: bool = True      # só lê? então pode rodar em paralelo
    externo: bool = False             # devolve texto de fora (não confiável)?

    def schema(self) -> dict[str, Any]:
        """Formato que a API espera em `tools=[...]`."""
        schema = self.Entrada.model_json_schema()
        schema.pop("title", None)
        return {"name": self.nome, "description": self.descricao, "input_schema": schema}


@dataclass
class Resultado:
    conteudo: str
    erro: bool = False


class RegistroDeFerramentas:
    def __init__(self) -> None:
        self._ferramentas: dict[str, Ferramenta] = {}

    def registrar(self, ferramenta: Ferramenta) -> None:
        if ferramenta.nome in self._ferramentas:
            raise ValueError(f"Ferramenta duplicada: {ferramenta.nome}")
        self._ferramentas[ferramenta.nome] = ferramenta

    def obter(self, nome: str) -> Ferramenta | None:
        return self._ferramentas.get(nome)

    def nomes(self) -> list[str]:
        return sorted(self._ferramentas)

    def schemas(self) -> list[dict[str, Any]]:
        # Ordem sempre igual (alfabética): mudar a ordem invalida o cache do prompt.
        return [self._ferramentas[n].schema() for n in self.nomes()]

    def executar(self, nome: str, argumentos: dict[str, Any]) -> Resultado:
        """Valida os argumentos e roda a função. Nunca deixa exceção escapar:
        erros viram texto para o modelo poder se corrigir."""
        ferramenta = self.obter(nome)
        if ferramenta is None:
            disponiveis = ", ".join(self.nomes())
            return Resultado(f"Ferramenta '{nome}' não existe. Disponíveis: {disponiveis}", erro=True)
        try:
            args = ferramenta.Entrada.model_validate(argumentos)
        except ValidationError as e:
            return Resultado(f"Argumentos inválidos para {nome}: {e.errors(include_url=False)}", erro=True)
        try:
            return Resultado(ferramenta.funcao(**args.model_dump()))
        except Exception as e:  # noqa: BLE001 - queremos devolver qualquer falha ao modelo
            return Resultado(f"Erro ao executar {nome}: {type(e).__name__}: {e}", erro=True)
