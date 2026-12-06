# AI Quiz Generator

A Python application that generates multiple-choice quizzes with AI. Enter a topic, paste lecture notes, or load a `.txt` file, answer ten questions in the terminal or browser, and get your score with a review of incorrect answers.

## How quizzes are generated

The app asks three AI models in order and uses the first one that returns a valid quiz:

1. **Groq** — OpenAI's open model `openai/gpt-oss-120b`, hosted on [Groq](https://groq.com). Fast (about 3 seconds) and reliable in the evening.
2. **Google Gemini** `gemini-3.5-flash-lite`
3. **Google Gemini** `gemini-3.6-flash`

Each model gets 30 seconds before the app moves on to the next one. Groq is first because Gemini is often overloaded in the evening (US daytime). Groq is optional: without a Groq key, the app uses the two Gemini models only.

## Run locally

You need [Python 3.10+](https://www.python.org/downloads/) and [Git](https://git-scm.com/downloads).

### 1. Get the code

```bash
git clone https://github.com/MasterUBT/AIQuizGenerator.git
cd AIQuizGenerator
```

### 2. Create the virtual environment and install the packages

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

When the environment is active, `(.venv)` appears at the start of the prompt. Activate it again each time you open a new terminal. On Windows, if PowerShell says running scripts is disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and try again.

On macOS/Linux, `make setup` does this step for you.

### 3. Get the API keys

Both are free; the free tiers are enough for this project.

**Groq** (recommended, used first):

1. Go to [console.groq.com/keys](https://console.groq.com/keys) and sign in.
2. Click **Create API Key** and copy the key. It is only shown once.

**Google Gemini** (required, used when Groq fails):

1. Go to [Google AI Studio](https://aistudio.google.com/apikey) and sign in with a Google account.
2. Click **Create API key** and copy the key.

### 4. Add the keys to a `.env` file

Create `.env` from the example file:

```bash
copy .env.example .env    # Windows
cp .env.example .env      # macOS/Linux
```

Open `.env` and paste your keys after the equals signs, with no quotes or spaces:

```text
GEMINI_API_KEY=your-gemini-key-here
GROQ_API_KEY=your-groq-key-here
```

`.env` is listed in `.gitignore`, so your keys stay on your computer. Never commit them or post them anywhere.

Groq's free tier allows about 8,000 tokens per minute (about 4 quizzes). When that limit is reached, or a lecture is too long for Groq, the app moves on to Gemini.

### 5. Start the app

```bash
python -m ai_quiz_generator.web               # browser at http://127.0.0.1:5000
python -m ai_quiz_generator.main              # terminal
python -m ai_quiz_generator.main --practice   # sample quiz, no API key needed
```

On macOS/Linux you can use `make web`, `make run` or `make practice` instead. Press `Ctrl+C` in the terminal to stop the app.

## Using the app

1. Choose a source: type a **topic**, **paste lecture notes**, or upload a **`.txt` file** (UTF-8, up to 1 MB).
2. Answer the ten questions (A–D). In the terminal, type `/cancel` to go back to the menu.
3. See your score. The browser also explains every answer.
4. Save a review of your wrong answers, with explanations, as a `.txt` file: the **Download review** button in the browser, or an export path in the terminal. The terminal never overwrites an existing file.

If a model is slow or fails, the app shows a short note and moves on to the next one.

## Tests

```bash
python -m pytest -q
```

The tests use fake AI clients, so they run offline and need no API keys.

## Project structure

```text
ai_quiz_generator/
├── domain/              Validated, immutable data classes
│   ├── question.py      Question: text, options A–D, correct answer, explanation
│   ├── quiz.py          Quiz: a topic and exactly ten questions
│   └── quiz_result.py   QuizResult: score, answers, wrong question IDs
├── ai/                  AI providers behind one AIProvider interface
│   ├── provider.py      AIProvider protocol and error types
│   ├── groq_provider.py     Groq (tried first)
│   ├── gemini_provider.py   Google Gemini
│   ├── fallback_provider.py Tries the next provider when one fails
│   ├── retrying_provider.py Asks the same model again for an invalid quiz
│   ├── quiz_request.py  Prompt and JSON schema shared by all providers
│   └── deadline.py      30-second limit per request
├── services/
│   ├── quiz_generator.py    Turns AI output into a validated Quiz
│   ├── quiz_session.py      Records answers and finishes the quiz
│   └── scoring.py           Scorer (abstract) and ExactMatchScorer
├── infrastructure/
│   ├── input_reader.py      Reads lecture .txt files
│   ├── quiz_exporter.py     Writes the review of wrong answers
│   └── fixture_provider.py  Sample quiz for --practice
├── cli/terminal_ui.py   Terminal interface
├── web/                 Flask browser interface (app.py, templates, static)
└── main.py              Reads .env and builds the provider chain
```
