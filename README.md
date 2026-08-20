# AI Quiz Generator

An AI-powered multiple-choice quiz generator with two front-ends:

- **CLI** — generate a quiz and take it right in your terminal.
- **Web UI** — a single-page app (Flask) that generates and plays quizzes in
  the browser.

Give it a topic and it asks an LLM (OpenRouter's free models or Gemini's free
tier) to write the quiz, with explanations for every answer.

## Setup

```bash
cd ai_quiz_generator
pip install -r requirements.txt
cp .env.example .env
# then edit .env and paste in your key(s)
```

Get a free key from whichever backend you want:
- OpenRouter: https://openrouter.ai/keys
- Gemini: https://aistudio.google.com/apikey

You only need to fill in the key for the backend you plan to use.

## Usage

Generate and immediately play a quiz:
```bash
python main.py -t "Operating Systems" -n 5 -d medium --backend gemini --play
```

Generate with OpenRouter (default backend) and save it instead of playing:
```bash
python main.py -t "React Hooks" -n 8 -d hard -o react_quiz.json
```

Load a saved quiz and play it later (no API call, works offline):
```bash
python main.py --load react_quiz.json --play
```

Prompted for a topic interactively if you don't pass `-t`:
```bash
python main.py --play
```

## Flags

| Flag | Description | Default |
|---|---|---|
| `--backend` | `openrouter` or `gemini` | `openrouter` |
| `-t, --topic` | Quiz topic | prompts if omitted |
| `-n, --num` | Number of questions | `5` |
| `-d, --difficulty` | `easy` / `medium` / `hard` | `medium` |
| `-o, --output` | Save quiz JSON to this path | — |
| `--play` | Take the quiz after generating | off |
| `--no-shuffle` | Keep question order as generated | off |
| `--load` | Load a saved quiz JSON and play it | — |

## Web UI

```bash
python web.py
```

Then open http://localhost:5003. Pick a topic, number of questions,
difficulty and backend, generate the quiz in the browser, and take it with
instant per-answer feedback. Available backends are detected from your `.env`
(see `/api/config`).

API endpoints:

| Endpoint | Description |
|---|---|
| `GET /` | The quiz app |
| `POST /api/generate` | Generate a quiz (`topic`, `num_questions`, `difficulty`, `backend` in the JSON body) |
| `POST /api/check` | Check a single answer (`selected_index`, `correct_index`, `explanation`) |
| `GET /api/config` | Which backends are configured/available |

## Notes

- Free-tier model availability on OpenRouter rotates — `openrouter/free`
  (the default) auto-routes to a working free model so you don't have to
  chase specific model IDs. You can pin one yourself via `OPENROUTER_MODEL`
  in `.env` if you want.
- Both free tiers are rate-limited. If you hit a 429, wait a bit or switch
  `--backend`.
- Saved quiz JSON is plain and simple — easy to hand-edit or feed into
  something else later (e.g. a web/React front-end).
