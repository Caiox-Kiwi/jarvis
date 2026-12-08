"""Entrada e saída do Jarvis: microfone e alto-falante, ou teclado e tela.

O modo texto serve para testar sem microfone (python -m jarvis --texto).
"""

import queue
import threading


class Falante:
    """Fala em voz alta usando o pyttsx3 (funciona offline, usa as vozes do Windows).

    O pyttsx3 não gosta de ser chamado por várias threads ao mesmo tempo, então
    tudo que precisa ser falado entra numa fila e uma única thread fala.
    """

    def __init__(self, velocidade: int = 190) -> None:
        import pyttsx3

        self._fila: queue.Queue[str | None] = queue.Queue()
        self._pronto = threading.Event()
        self._velocidade = velocidade
        self._pyttsx3 = pyttsx3
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self) -> None:
        motor = self._pyttsx3.init()
        motor.setProperty("rate", self._velocidade)
        for voz in motor.getProperty("voices"):
            nome = f"{voz.id} {voz.name}".lower()
            if "pt" in nome and ("br" in nome or "brazil" in nome or "maria" in nome or "daniel" in nome):
                motor.setProperty("voice", voz.id)
                break
        while True:
            texto = self._fila.get()
            if texto is None:
                break
            motor.say(texto)
            motor.runAndWait()
            self._fila.task_done()

    def falar(self, texto: str) -> None:
        print(f"Jarvis: {texto}")
        self._fila.put(texto)
        self._fila.join()  # espera terminar de falar antes de voltar a ouvir


class Ouvinte:
    """Escuta o microfone e transforma a fala em texto.

    Grava com o `sounddevice` (já vem pronto para Windows, sem compilar nada),
    detecta sozinho quando você começa e termina de falar pelo volume do som,
    e envia o áudio para o reconhecimento de voz gratuito do Google.
    """

    TAXA = 16000          # amostras por segundo (qualidade de telefone, ideal para voz)
    BLOCO = 480           # 30 ms de áudio por leitura
    SILENCIO_FINAL = 0.8  # segundos de silêncio que encerram a frase
    MAX_FRASE = 10        # duração máxima de uma frase (s)
    ESPERA = 8            # quanto tempo espera você começar a falar (s)

    def __init__(self, idioma: str = "pt-BR") -> None:
        import numpy as np
        import sounddevice as sd

        self.np, self.sd, self.idioma = np, sd, idioma
        print("Calibrando o microfone para o barulho do ambiente...")
        ruido = sd.rec(self.TAXA, samplerate=self.TAXA, channels=1, dtype="int16")
        sd.wait()
        # O limite para considerar "fala" fica bem acima do barulho de fundo.
        self.limite = max(self._volume(ruido) * 2.5, 300)

    def _volume(self, bloco) -> float:
        return float(self.np.sqrt(self.np.mean(bloco.astype(self.np.float32) ** 2)))

    def gravar_frase(self) -> bytes | None:
        """Espera a pessoa começar a falar e grava até ela ficar em silêncio."""
        blocos_por_seg = self.TAXA / self.BLOCO
        antes = []        # um pedacinho antes da fala, para não cortar o começo da palavra
        frase = []
        falando = False
        silencio = 0
        with self.sd.InputStream(samplerate=self.TAXA, channels=1, dtype="int16", blocksize=self.BLOCO) as stream:
            for i in range(int((self.ESPERA + self.MAX_FRASE) * blocos_por_seg)):
                bloco, _ = stream.read(self.BLOCO)
                alto = self._volume(bloco) > self.limite
                if not falando:
                    antes = (antes + [bloco])[-10:]
                    if alto:
                        falando, frase = True, list(antes)
                    elif i > self.ESPERA * blocos_por_seg:
                        return None  # ninguém falou
                    continue
                frase.append(bloco)
                silencio = 0 if alto else silencio + 1
                if silencio > self.SILENCIO_FINAL * blocos_por_seg or len(frase) > self.MAX_FRASE * blocos_por_seg:
                    break
        return self.np.concatenate(frase).tobytes() if frase else None

    def ouvir(self) -> str | None:
        print("Ouvindo...")
        audio = self.gravar_frase()
        if not audio:
            return None
        try:
            texto = reconhecer_google(audio, self.TAXA, self.idioma)
        except OSError:
            print("Sem conexão com o serviço de reconhecimento de voz.")
            return None
        if texto:
            print(f"Você: {texto}")
        return texto


# Mesmo serviço gratuito que a biblioteca SpeechRecognition usa.
URL_GOOGLE = "http://www.google.com/speech-api/v2/recognize?client=chromium&lang={idioma}&key=AIzaSyBOti4mM-6x9WDnZIjIeyEU21OpBXqWBgw"


def reconhecer_google(audio_pcm: bytes, taxa: int, idioma: str = "pt-BR") -> str | None:
    """Envia áudio PCM 16 bits mono para o Google e devolve o texto reconhecido."""
    import urllib.request

    requisicao = urllib.request.Request(
        URL_GOOGLE.format(idioma=idioma),
        data=audio_pcm,
        headers={"Content-Type": f"audio/l16; rate={taxa}"},
    )
    with urllib.request.urlopen(requisicao, timeout=15) as resposta:
        return ler_resposta_google(resposta.read().decode("utf-8"))


def ler_resposta_google(corpo: str) -> str | None:
    """O Google devolve várias linhas JSON; a primeira costuma vir vazia."""
    import json

    for linha in corpo.splitlines():
        if not linha.strip():
            continue
        try:
            resultados = json.loads(linha).get("result", [])
        except json.JSONDecodeError:
            continue
        for resultado in resultados:
            alternativas = resultado.get("alternative", [])
            if alternativas and alternativas[0].get("transcript"):
                return alternativas[0]["transcript"]
    return None


class TecladoTela:
    """Mesma interface do Ouvinte/Falante, mas pelo terminal."""

    def ouvir(self) -> str | None:
        try:
            return input("Você: ")
        except EOFError:
            return "sair"

    def falar(self, texto: str) -> None:
        print(f"Jarvis: {texto}")
