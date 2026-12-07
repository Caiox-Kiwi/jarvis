"""Os comandos que o Jarvis entende.

Cada comando é uma função registrada com o decorador @comando, junto com as
expressões regulares (regex) que ativam ele. Para criar um comando novo, basta
escrever uma função nova aqui. O resto do programa não precisa mudar.
"""

import random
import re
import threading
import urllib.parse
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable

from .config import Config
from .ia import ChatIA
from .sistema import Sistema
from .texto import extrair_numero, normalizar

DIAS_DA_SEMANA = ["segunda-feira", "terça-feira", "quarta-feira", "quinta-feira",
                  "sexta-feira", "sábado", "domingo"]
MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


@dataclass
class Resposta:
    texto: str
    encerrar: bool = False


@dataclass
class Contexto:
    """Tudo que um comando pode usar: configurações, o sistema, a IA e uma forma de falar depois."""
    config: Config
    sistema: Sistema
    ia: ChatIA
    falar_depois: Callable[[str], None] = lambda texto: None
    agora: Callable[[], datetime] = datetime.now
    timers: list[threading.Timer] = field(default_factory=list)


Acao = Callable[[re.Match, Contexto], Resposta]
_COMANDOS: list[tuple[re.Pattern, Acao]] = []


def comando(*padroes: str):
    def registrar(funcao: Acao) -> Acao:
        for padrao in padroes:
            _COMANDOS.append((re.compile(padrao), funcao))
        return funcao
    return registrar


def interpretar(frase: str, ctx: Contexto) -> Resposta:
    """Recebe a frase falada e devolve o que o Jarvis deve responder."""
    texto = normalizar(frase)
    if not texto:
        return Resposta("Não entendi, pode repetir?")
    for padrao, acao in _COMANDOS:
        achado = padrao.search(texto)
        if achado:
            return acao(achado, ctx)
    # Nenhum comando reconhecido: vira conversa com a IA.
    return Resposta(ctx.ia.perguntar(frase))


# ---------------------------------------------------------------- comandos

@comando(r"^(sair|desligar|desligue|tchau|encerrar|ate mais)\b")
def sair(_m, _ctx):
    return Resposta("Até mais! Desligando.", encerrar=True)


@comando(r"\b(que horas|horas sao|que hora)\b")
def hora(_m, ctx):
    agora = ctx.agora()
    return Resposta(f"Agora são {agora.hour} horas e {agora.minute:02d} minutos.")


@comando(r"\b(que dia e hoje|qual a data|data de hoje|que dia hoje)\b")
def data(_m, ctx):
    hoje = ctx.agora()
    return Resposta(f"Hoje é {DIAS_DA_SEMANA[hoje.weekday()]}, {hoje.day} de "
                    f"{MESES[hoje.month - 1]} de {hoje.year}.")


@comando(r"\b(?:toca|tocar|toque|coloca|coloque) (?:a musica |o video )?(.+?)(?: no youtube)?$")
def tocar(m, ctx):
    busca = m.group(1)
    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote(busca)
    ctx.sistema.abrir_url(url)
    return Resposta(f"Procurando {busca} no YouTube.")


@comando(r"\b(?:pesquisa|pesquisar|pesquise|procura|procure|busca|buscar|busque)(?: por| sobre)? (.+?)(?: no (google|youtube))?$")
def pesquisar(m, ctx):
    termo, onde = m.group(1), m.group(2) or "google"
    base = ("https://www.youtube.com/results?search_query=" if onde == "youtube"
            else "https://www.google.com/search?q=")
    ctx.sistema.abrir_url(base + urllib.parse.quote(termo))
    return Resposta(f"Pesquisando {termo} no {onde.capitalize()}.")


@comando(r"\b(?:abre|abrir|abra|inicia|iniciar|inicie|executa|execute) (?:o |a |os |as )?(.+)$")
def abrir(m, ctx):
    alvo = m.group(1).strip()
    if alvo in ctx.config.sites:
        ctx.sistema.abrir_url(ctx.config.sites[alvo])
        return Resposta(f"Abrindo o {alvo}.")
    if alvo in ctx.config.programas:
        ctx.sistema.abrir_programa(ctx.config.programas[alvo])
        return Resposta(f"Abrindo {alvo}.")
    if re.fullmatch(r"[\w-]+(\.[\w-]+)+", alvo.replace(" ponto ", ".")):
        site = alvo.replace(" ponto ", ".")
        ctx.sistema.abrir_url("https://" + site)
        return Resposta(f"Abrindo {site}.")
    return Resposta(f"Não sei abrir {alvo} ainda. Você pode me ensinar no arquivo config ponto py.")


@comando(r"\b(?:anota|anotar|anote|lembra|lembre)(?: que| de| ai)? (.+)$")
def anotar(m, ctx):
    nota = m.group(1).strip()
    with ctx.config.arquivo_notas.open("a", encoding="utf-8") as arquivo:
        arquivo.write(f"{ctx.agora():%d/%m/%Y %H:%M} - {nota}\n")
    return Resposta(f"Anotado: {nota}.")


@comando(r"\b(le|ler|leia|quais sao) (as |minhas )?(notas|anotacoes)\b")
def ler_notas(_m, ctx):
    if not ctx.config.arquivo_notas.exists():
        return Resposta("Você ainda não tem nenhuma anotação.")
    linhas = ctx.config.arquivo_notas.read_text(encoding="utf-8").strip().splitlines()
    ultimas = [linha.split(" - ", 1)[-1] for linha in linhas[-5:]]
    return Resposta(f"Você tem {len(linhas)} anotações. As últimas são: " + "; ".join(ultimas) + ".")


@comando(r"\b(?:timer|temporizador|cronometro|alarme|me avisa)\b.*?\b(\w+) (minuto|minutos|segundo|segundos)\b")
def timer(m, ctx):
    quantidade = extrair_numero(m.group(1))
    if not quantidade:
        return Resposta("Quantos minutos você quer no timer?")
    segundos = quantidade * (60 if m.group(2).startswith("minuto") else 1)
    unidade = m.group(2)
    t = threading.Timer(segundos, ctx.falar_depois, args=[f"Ei! Seu timer de {quantidade} {unidade} acabou."])
    t.daemon = True
    t.start()
    ctx.timers.append(t)
    return Resposta(f"Timer de {quantidade} {unidade} iniciado.")


@comando(r"\b(cara ou coroa)\b")
def cara_ou_coroa(_m, _ctx):
    return Resposta(f"Deu {random.choice(['cara', 'coroa'])}!")


@comando(r"\b(?:sorteia|sortear|sorteie) um numero (?:de|entre) (\w+) (?:a|e|ate) (\w+)")
def sortear(m, _ctx):
    inicio, fim = extrair_numero(m.group(1)), extrair_numero(m.group(2))
    if inicio is None or fim is None or inicio > fim:
        return Resposta("Não entendi o intervalo do sorteio.")
    return Resposta(f"O número sorteado foi {random.randint(inicio, fim)}.")


@comando(r"\b(esquece|esqueca|limpa|limpar) (a |nossa )?conversa\b")
def limpar_conversa(_m, ctx):
    ctx.ia.limpar()
    return Resposta("Pronto, esqueci nossa conversa.")


@comando(r"\b(o que voce (sabe|consegue) fazer|ajuda|comandos)\b")
def ajuda(_m, _ctx):
    return Resposta(
        "Eu abro programas e sites, pesquiso no Google e no YouTube, toco músicas, digo a hora e a data, "
        "faço anotações, crio timers, tiro cara ou coroa e converso sobre qualquer assunto."
    )
