# AI Quiz Generator

A Python application that generates multiple-choice quizzes with the Google Gemini API. Enter a topic, paste lecture notes, or load a `.txt` file, answer ten questions in the terminal or browser, and get your score with a review of incorrect answers.

## Setup

Requires Python 3.10+.

```bash
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your `GEMINI_API_KEY`.

## Usage

```bash
python -m ai_quiz_generator.main              # terminal
python -m ai_quiz_generator.main --practice   # sample quiz, no API key
python -m ai_quiz_generator.web               # browser at http://127.0.0.1:5000
```

## Tests

```bash
python -m pytest -q
```

## Project structure

```text
ai_quiz_generator/
├── domain/           Question, Quiz, QuizResult
├── ai/               Gemini providers
├── services/         QuizGenerator, QuizSession, Scorer
├── infrastructure/   File input and review export
├── cli/              Terminal interface
└── web/              Flask web interface
```
