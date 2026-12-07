"""Ponto de entrada: python -m jarvis  (ou: python -m jarvis --texto)."""

import argparse

from .assistente import Assistente
from .comandos import Contexto
from .config import Config
from .ia import ChatIA
from .sistema import SistemaReal


def main() -> None:
    parser = argparse.ArgumentParser(description="Jarvis, seu assistente de voz.")
    parser.add_argument("--texto", action="store_true", help="usar teclado e tela em vez de microfone")
    args = parser.parse_args()

    config = Config.do_ambiente()
    ia = ChatIA(config.ia_chave, config.ia_url, config.ia_modelo)
    ctx = Contexto(config=config, sistema=SistemaReal(), ia=ia)

    if args.texto:
        from .voz import TecladoTela
        io = TecladoTela()
        config.exigir_palavra_de_ativacao = False  # no teclado não precisa chamar pelo nome
        entrada, saida = io, io
    else:
        from .voz import Falante, Ouvinte
        entrada, saida = Ouvinte(config.idioma), Falante()
        print(f'Diga "{config.nome.capitalize()}" antes de cada comando. Ex.: "{config.nome.capitalize()}, que horas são?"')

    if not ia.disponivel:
        print("Dica: configure IA_API_KEY no arquivo .env para conversar com IA.")

    try:
        Assistente(ctx, entrada, saida).executar()
    except KeyboardInterrupt:
        print("\nAté mais!")


if __name__ == "__main__":
    main()
