"""Conversa com IA usando qualquer API no formato da OpenAI (chat/completions).

Funciona com Groq (tem plano grátis), OpenAI, Google Gemini (endpoint compatível),
OpenRouter etc. Basta trocar IA_BASE_URL, IA_MODELO e IA_API_KEY no .env.
"""

import json
import urllib.error
import urllib.request

PERSONALIDADE = (
    "Você é o Jarvis, um assistente de voz educado, direto e com um toque de humor. "
    "Responda sempre em português do Brasil, em no máximo 3 frases curtas, "
    "porque sua resposta será falada em voz alta. Não use markdown nem emojis."
)


class ChatIA:
    def __init__(self, chave: str | None, url_base: str, modelo: str, max_historico: int = 10):
        self.chave = chave
        self.url = url_base.rstrip("/") + "/chat/completions"
        self.modelo = modelo
        self.max_historico = max_historico
        self.historico: list[dict] = []

    @property
    def disponivel(self) -> bool:
        return bool(self.chave)

    def perguntar(self, pergunta: str) -> str:
        if not self.disponivel:
            return ("Ainda não sei responder isso. Configure uma chave de IA no arquivo ponto env "
                    "para eu conseguir conversar sobre qualquer assunto.")

        self.historico.append({"role": "user", "content": pergunta})
        # Guarda só as últimas mensagens para a conversa ter contexto sem ficar cara.
        self.historico = self.historico[-self.max_historico:]
        corpo = {
            "model": self.modelo,
            "messages": [{"role": "system", "content": PERSONALIDADE}, *self.historico],
            "temperature": 0.7,
        }
        requisicao = urllib.request.Request(
            self.url,
            data=json.dumps(corpo).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.chave}",
                "Content-Type": "application/json",
                # Algumas APIs (como a Groq, protegida pelo Cloudflare) recusam com 403 o
                # User-Agent padrão do urllib ("Python-urllib"), então mandamos um próprio.
                "User-Agent": "Jarvis/1.0 (assistente de voz em Python)",
            },
        )
        try:
            with urllib.request.urlopen(requisicao, timeout=30) as resposta:
                dados = json.load(resposta)
            texto = dados["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as erro:
            self.historico.pop()
            detalhe = erro.read().decode("utf-8", errors="ignore")[:200]
            print(f"[IA] erro {erro.code}: {detalhe}")
            if erro.code == 401:
                return "Minha chave de IA foi recusada. Confira o IA_API_KEY no arquivo ponto env."
            if erro.code == 404:
                return "O modelo de IA configurado não existe. Confira o IA_MODELO no arquivo ponto env."
            return f"Tive um problema para falar com a IA, erro {erro.code}."
        except (urllib.error.URLError, KeyError, IndexError, json.JSONDecodeError) as erro:
            self.historico.pop()
            return f"Tive um problema para falar com a IA: {erro}"

        self.historico.append({"role": "assistant", "content": texto})
        return texto

    def limpar(self) -> None:
        self.historico.clear()
