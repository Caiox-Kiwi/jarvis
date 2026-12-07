"""Configurações do Jarvis, lidas de variáveis de ambiente (arquivo .env)."""

import os
from dataclasses import dataclass, field
from pathlib import Path


def carregar_env(caminho: Path = Path(".env")) -> None:
    """Lê um arquivo .env simples (CHAVE=valor) sem precisar de biblioteca extra."""
    if not caminho.exists():
        return
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))


# Programas que o Jarvis sabe abrir no Windows. A chave é como você fala o nome.
PROGRAMAS_PADRAO = {
    "bloco de notas": "notepad",
    "notepad": "notepad",
    "calculadora": "calc",
    "paint": "mspaint",
    "explorador": "explorer",
    "arquivos": "explorer",
    "chrome": "chrome",
    "navegador": "chrome",
    "vs code": "code",
    "vscode": "code",
    "visual studio code": "code",
    "spotify": "spotify",
    "discord": "discord",
    "terminal": "cmd",
    "prompt de comando": "cmd",
    "configuracoes": "ms-settings:",
}

# Sites que ele abre direto pelo nome.
SITES_PADRAO = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "whatsapp": "https://web.whatsapp.com",
    "instagram": "https://www.instagram.com",
    "linkedin": "https://www.linkedin.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
}


@dataclass
class Config:
    nome: str = "jarvis"
    # Se True, ele só obedece quando você chama pelo nome ("Jarvis, abre o YouTube").
    exigir_palavra_de_ativacao: bool = True
    idioma: str = "pt-BR"
    arquivo_notas: Path = Path("notas.txt")
    programas: dict[str, str] = field(default_factory=lambda: dict(PROGRAMAS_PADRAO))
    sites: dict[str, str] = field(default_factory=lambda: dict(SITES_PADRAO))
    # IA: qualquer API compatível com o formato da OpenAI (OpenAI, Groq, Gemini, OpenRouter...)
    ia_chave: str | None = None
    ia_url: str = "https://api.groq.com/openai/v1"
    ia_modelo: str = "llama-3.3-70b-versatile"

    @classmethod
    def do_ambiente(cls) -> "Config":
        carregar_env()
        return cls(
            nome=os.getenv("JARVIS_NOME", "jarvis").lower(),
            exigir_palavra_de_ativacao=os.getenv("JARVIS_ATIVACAO", "1") != "0",
            ia_chave=os.getenv("IA_API_KEY") or None,
            ia_url=os.getenv("IA_BASE_URL", cls.ia_url),
            ia_modelo=os.getenv("IA_MODELO", cls.ia_modelo),
        )
