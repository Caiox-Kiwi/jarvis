# Jarvis: assistente de voz em Python

Assistente pessoal que **ouve comandos de voz em português**, controla o computador e conversa com IA. É inspirado no Jarvis do Homem de Ferro.

```
Você:   "Jarvis, abre o YouTube"
Jarvis: "Abrindo o youtube."
Você:   "Jarvis, me avisa daqui a cinco minutos"
Jarvis: "Timer de 5 minutos iniciado."
Você:   "Jarvis, explica o que é recursão"
Jarvis: "Recursão é quando uma função chama ela mesma..."
```

## Funcionalidades

| Comando (exemplos) | O que faz |
|---|---|
| "abre o YouTube", "abre a calculadora", "abre github ponto com" | Abre sites e programas |
| "pesquisa receita de bolo", "pesquise quicksort no youtube" | Pesquisa no Google ou no YouTube |
| "toca Legião Urbana" | Procura a música no YouTube |
| "que horas são", "que dia é hoje" | Hora e data |
| "anota que tenho prova na sexta", "lê minhas notas" | Bloco de anotações por voz |
| "timer de dez minutos" | Timer que avisa falando |
| "cara ou coroa", "sorteia um número de 1 a 10" | Sorteios |
| qualquer outra pergunta | Conversa com IA (com memória da conversa) |

## Como rodar

Requisitos: Python 3.10+ e um microfone.

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env          # Linux/Mac: cp .env.example .env

python -m jarvis                # modo voz
python -m jarvis --texto        # modo texto, para testar sem microfone
```

**IA (opcional):** crie uma chave gratuita em [console.groq.com](https://console.groq.com/keys) e coloque em `IA_API_KEY` no `.env`. O projeto funciona com qualquer API compatível com a da OpenAI (OpenAI, Groq, Gemini, OpenRouter): basta trocar `IA_BASE_URL` e `IA_MODELO`.

## Testes

```bash
python -m pytest
```

Os testes usam um `SistemaFalso` que só registra o que seria aberto. Assim dá pra testar todos os comandos sem abrir nada de verdade no computador.

## Arquitetura

```
jarvis/
├── __main__.py     # ponto de entrada (modo voz ou texto)
├── assistente.py   # ciclo ouvir → entender → agir → responder + palavra de ativação
├── comandos.py     # todos os comandos, registrados com o decorador @comando
├── voz.py          # microfone (sounddevice + detecção de fala por volume), reconhecimento e fala (pyttsx3)
├── ia.py           # cliente HTTP para chat com IA, com histórico da conversa
├── sistema.py      # o que mexe no computador (abrir apps/sites), isolado para testes
├── config.py       # configurações, .env, programas e sites conhecidos
└── texto.py        # normalização do texto falado e números por extenso
```

Decisões de projeto:
- **Padrão de registro de comandos:** cada comando é uma função com regex. Para adicionar um comando novo, basta criar uma função com `@comando(...)`, sem mexer em `if/elif` gigante.
- **Injeção de dependência:** os comandos recebem um `Contexto` com o sistema, a IA e o relógio. Por isso dá pra testar com objetos falsos, até com a hora fixa.
- **Microfone sem PyAudio:** a gravação usa `sounddevice` (instala sem compilar no Windows) e detecta o início e o fim da frase pela energia do som (RMS), com calibração do ruído ambiente.
- **Fala em thread única:** o `pyttsx3` não é thread-safe. O timer fala numa thread diferente, então as falas passam por uma fila.
- **Sem dependência para a IA:** o cliente usa só `urllib` da biblioteca padrão.

## Como adicionar um comando

```python
# jarvis/comandos.py
@comando(r"\b(conta uma piada)\b")
def piada(_m, _ctx):
    return Resposta("Por que o programador foi ao médico? Porque estava com um bug!")
```

## Próximos passos

- [ ] Controlar volume e brilho
- [ ] Previsão do tempo com API pública
- [ ] Interface gráfica com animação enquanto fala
