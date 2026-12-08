# Termos do laboratório e dos apêndices de Python e bibliotecas
# Cada termo começa com "## ". A linha "sinonimos:" é opcional.

## Caderno Jupyter
sinonimos: cadernos Jupyter, notebook, notebooks, Jupyter, caderno, cadernos
Um arquivo `.ipynb` que mistura texto e código em células. Você roda uma célula de cada vez e vê a saída logo abaixo dela. É bom para experimentar e aprender, porque cada passo fica visível.

## Kernel
sinonimos: kernels, núcleo do Jupyter
O processo Python que roda as células de um caderno. Ele guarda as variáveis entre uma célula e outra. Reiniciar o kernel apaga tudo da memória, como abrir um Python novo.

## Biblioteca padrão
sinonimos: stdlib, biblioteca padrão do Python
Os módulos que já vêm com o Python, sem instalar nada: `json`, `pathlib`, `sqlite3`, `re`, `datetime` e muitos outros. Pacotes de fora, como `anthropic` e `pydantic`, são instalados pelo `uv sync`.

## Assinatura
sinonimos: assinaturas, assinatura da função
A primeira linha de uma função: o nome, os parâmetros com seus tipos e o tipo do que ela devolve. Em `def somar(a: int, b: int) -> int`, a função recebe dois inteiros e devolve um inteiro.

## Dica de tipo
sinonimos: dicas de tipo, type hint, type hints, anotação de tipo, anotações de tipo
A parte `: int` ou `-> str` numa função. O Python não confere os tipos na hora de rodar. Eles servem para quem lê o código, para o editor e para ferramentas como o Pydantic.
