"""O ciclo principal: ouvir → entender → agir → responder."""

from .comandos import Contexto, Resposta, interpretar
from .texto import normalizar


class Assistente:
    def __init__(self, ctx: Contexto, entrada, saida) -> None:
        self.ctx = ctx
        self.entrada = entrada
        self.saida = saida
        ctx.falar_depois = saida.falar

    def tratar(self, frase: str) -> Resposta | None:
        """Decide se a frase é para o Jarvis e, se for, executa o comando."""
        nome = self.ctx.config.nome
        texto = normalizar(frase)
        if self.ctx.config.exigir_palavra_de_ativacao:
            palavras = texto.split()
            if nome not in palavras:
                return None  # não chamaram o Jarvis, ignora
            # Tudo que vem depois do nome é o comando: "ô jarvis abre o youtube" -> "abre o youtube"
            frase = " ".join(palavras[palavras.index(nome) + 1:])
            if not frase:
                return Resposta("Sim? Estou ouvindo.")
        return interpretar(frase, self.ctx)

    def executar(self) -> None:
        self.saida.falar(f"Olá! {self.ctx.config.nome.capitalize()} online. Como posso ajudar?")
        while True:
            frase = self.entrada.ouvir()
            if not frase:
                continue
            resposta = self.tratar(frase)
            if resposta is None:
                continue
            self.saida.falar(resposta.texto)
            if resposta.encerrar:
                break
