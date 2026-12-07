"""Tudo que mexe no computador fica aqui.

Separar isso das regras dos comandos deixa o código fácil de testar:
nos testes usamos um "sistema falso" que só anota o que seria feito.
"""

import os
import subprocess
import sys
import webbrowser
from typing import Protocol


class Sistema(Protocol):
    def abrir_url(self, url: str) -> None: ...
    def abrir_programa(self, comando: str) -> bool: ...


class SistemaReal:
    def abrir_url(self, url: str) -> None:
        webbrowser.open(url)

    def abrir_programa(self, comando: str) -> bool:
        try:
            if sys.platform.startswith("win"):
                # "start" encontra programas pelo nome (chrome, spotify, ms-settings: ...)
                os.system(f'start "" "{comando}"')
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-a", comando])
            else:
                subprocess.Popen([comando])
            return True
        except (OSError, FileNotFoundError):
            return False


class SistemaFalso:
    """Usado nos testes: guarda as ações em vez de executá-las."""

    def __init__(self) -> None:
        self.urls: list[str] = []
        self.programas: list[str] = []

    def abrir_url(self, url: str) -> None:
        self.urls.append(url)

    def abrir_programa(self, comando: str) -> bool:
        self.programas.append(comando)
        return True
