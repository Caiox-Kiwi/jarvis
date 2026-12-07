"""Funções utilitárias para tratar o texto reconhecido pela voz."""

import re
import unicodedata

# Palavras que os números falados costumam virar no reconhecimento de voz.
NUMEROS_POR_EXTENSO = {
    "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4,
    "cinco": 5, "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10,
    "quinze": 15, "vinte": 20, "trinta": 30, "quarenta": 40, "sessenta": 60,
}


def normalizar(texto: str) -> str:
    """Deixa o texto em minúsculas, sem acentos e sem pontuação extra.

    >>> normalizar("  Abra o Bloco de Notas!  ")
    'abra o bloco de notas'
    """
    texto = unicodedata.normalize("NFD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^\w\s:]", " ", texto)
    return re.sub(r"\s+", " ", texto).strip()


def extrair_numero(texto: str) -> int | None:
    """Encontra o primeiro número no texto, em dígitos ou por extenso."""
    achado = re.search(r"\d+", texto)
    if achado:
        return int(achado.group())
    for palavra in normalizar(texto).split():
        if palavra in NUMEROS_POR_EXTENSO:
            return NUMEROS_POR_EXTENSO[palavra]
    return None
