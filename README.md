# AI Quiz Generator

A Python application that generates multiple-choice quizzes with the Google Gemini API. Enter a topic, paste lecture notes, or load a `.txt` file, answer ten questions in the terminal or browser, and get your score with a review of incorrect answers.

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

### 3. Get a Gemini API key

1. Go to [Google AI Studio](https://aistudio.google.com/apikey) and sign in with a Google account.
2. Click **Create API key** and copy the key.

The free tier is enough for this project.

### 4. Add the key to a `.env` file

Create `.env` from the example file:

```bash
copy .env.example .env    # Windows
cp .env.example .env      # macOS/Linux
```

Open `.env` and paste your key after the equals sign, with no quotes or spaces:

```text
GEMINI_API_KEY=your-key-here
```

`.env` is listed in `.gitignore`, so your key stays on your computer. Never commit it or post it anywhere.

#### Optional: Groq as a backup

When Gemini is busy, the app tries a second Gemini model and then, if a Groq key is set, a free model on [Groq](https://groq.com). Each model gets 30 seconds. To turn it on, create a free key at [console.groq.com/keys](https://console.groq.com/keys) and add it to `.env`:

```text
GROQ_API_KEY=your-groq-key-here
```

Without it, the app uses Gemini only. Groq's free tier allows about 8,000 tokens per minute, so a very long lecture can be too big for it.

### 5. Start the app

```bash
python -m ai_quiz_generator.web               # browser at http://127.0.0.1:5000
python -m ai_quiz_generator.main              # terminal
python -m ai_quiz_generator.main --practice   # sample quiz, no API key needed
```

On macOS/Linux you can use `make web`, `make run` or `make practice` instead. Press `Ctrl+C` in the terminal to stop the app.

## Tests

```bash
python -m pytest -q
```

## Project structure

```text
ai_quiz_generator/
├── domain/           Question, Quiz, QuizResult
├── ai/               Gemini and Groq providers
├── services/         QuizGenerator, QuizSession, Scorer
├── infrastructure/   File input and review export
├── cli/              Terminal interface
└── web/              Flask web interface
```
