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
    """Escuta o microfone e transforma a fala em texto (reconhecimento do Google, grátis)."""

    def __init__(self, idioma: str = "pt-BR") -> None:
        import speech_recognition as sr

        self.sr = sr
        self.idioma = idioma
        self.reconhecedor = sr.Recognizer()
        self.reconhecedor.pause_threshold = 0.8
        self.microfone = sr.Microphone()
        with self.microfone as fonte:
            print("Calibrando o microfone para o barulho do ambiente...")
            self.reconhecedor.adjust_for_ambient_noise(fonte, duration=1)

    def ouvir(self) -> str | None:
        with self.microfone as fonte:
            print("Ouvindo...")
            try:
                audio = self.reconhecedor.listen(fonte, timeout=8, phrase_time_limit=10)
            except self.sr.WaitTimeoutError:
                return None
        try:
            texto = self.reconhecedor.recognize_google(audio, language=self.idioma)
            print(f"Você: {texto}")
            return texto
        except self.sr.UnknownValueError:
            return None
        except self.sr.RequestError:
            print("Sem conexão com o serviço de reconhecimento de voz.")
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
