from datetime import datetime

import pytest

from jarvis.assistente import Assistente
from jarvis.comandos import Contexto, interpretar
from jarvis.config import Config
from jarvis.ia import ChatIA
from jarvis.sistema import SistemaFalso
from jarvis.texto import extrair_numero, normalizar


class SaidaFalsa:
    def __init__(self):
        self.falas = []

    def falar(self, texto):
        self.falas.append(texto)


@pytest.fixture
def ctx(tmp_path):
    config = Config(arquivo_notas=tmp_path / "notas.txt")
    return Contexto(
        config=config,
        sistema=SistemaFalso(),
        ia=ChatIA(None, "http://exemplo", "modelo"),
        agora=lambda: datetime(2026, 12, 7, 19, 5),
    )


def test_normalizar_remove_acentos_e_pontuacao():
    assert normalizar("Que HORAS são?!") == "que horas sao"


@pytest.mark.parametrize("texto,esperado", [("5 minutos", 5), ("dez minutos", 10), ("nada", None)])
def test_extrair_numero(texto, esperado):
    assert extrair_numero(texto) == esperado


def test_hora(ctx):
    assert interpretar("Que horas são?", ctx).texto == "Agora são 19 horas e 05 minutos."


def test_data(ctx):
    assert interpretar("que dia é hoje", ctx).texto == "Hoje é segunda-feira, 7 de dezembro de 2026."


def test_abrir_site_conhecido(ctx):
    interpretar("abre o YouTube", ctx)
    assert ctx.sistema.urls == ["https://www.youtube.com"]


def test_abrir_programa(ctx):
    interpretar("abra a calculadora", ctx)
    assert ctx.sistema.programas == ["calc"]


def test_abrir_dominio_falado(ctx):
    interpretar("abre blumitalents ponto com", ctx)
    assert ctx.sistema.urls == ["https://blumitalents.com"]


def test_abrir_desconhecido(ctx):
    assert "Não sei abrir" in interpretar("abre o foguete", ctx).texto


def test_pesquisar_no_google(ctx):
    interpretar("pesquisa receita de bolo", ctx)
    assert ctx.sistema.urls == ["https://www.google.com/search?q=receita%20de%20bolo"]


def test_pesquisar_no_youtube(ctx):
    interpretar("pesquise sobre quicksort no youtube", ctx)
    assert ctx.sistema.urls[0].startswith("https://www.youtube.com/results?search_query=quicksort")


def test_tocar_musica(ctx):
    resposta = interpretar("toca the weeknd no youtube", ctx)
    assert resposta.texto == "Procurando the weeknd no YouTube."


def test_anotar_e_ler_notas(ctx):
    interpretar("anota que tenho prova de discreta na sexta", ctx)
    resposta = interpretar("lê minhas notas", ctx)
    assert "prova de discreta na sexta" in resposta.texto


def test_timer_por_extenso(ctx):
    resposta = interpretar("cria um timer de cinco minutos", ctx)
    assert resposta.texto == "Timer de 5 minutos iniciado."
    ctx.timers[0].cancel()


def test_sair(ctx):
    assert interpretar("tchau", ctx).encerrar


def test_sem_chave_ia_explica_como_configurar(ctx):
    assert "chave de IA" in interpretar("qual a capital da Austrália?", ctx).texto


def test_palavra_de_ativacao(ctx):
    assistente = Assistente(ctx, entrada=None, saida=SaidaFalsa())
    assert assistente.tratar("abre o youtube") is None  # não chamou o Jarvis
    assert assistente.tratar("Jarvis, abre o YouTube").texto == "Abrindo o youtube."
    assert assistente.tratar("Jarvis").texto == "Sim? Estou ouvindo."


def test_ler_resposta_do_google():
    from jarvis.voz import ler_resposta_google
    corpo = '{"result":[]}\n{"result":[{"alternative":[{"transcript":"que horas são","confidence":0.9},{"transcript":"que horas sao"}],"final":true}],"result_index":0}\n'
    assert ler_resposta_google(corpo) == "que horas são"
    assert ler_resposta_google('{"result":[]}\n') is None
