# ScamTrace

Meet Mitra, the elephant who never forgets a scam. Paste a suspicious SMS or WhatsApp message. ScamTrace marks the dangerous words, explains each one, and says what to do. The website opens in English; Hindi, Telugu and Tamil are in the language menu. When three different people report the same script, it recognises the campaign and warns everyone live.

![Start page](docs/screenshots/1-check.png)

![Result page](docs/screenshots/2-result.png)

## Run it

**On your computer.** Install Python 3.12 or newer, then double-click `start-windows.bat` (Windows) or run `./start.sh` (Mac, Linux). Open http://localhost:8000. The first start takes longer because it installs packages and trains the model.

**With Docker** (PostgreSQL, Redis and a separate worker, as in production):

```
cp .env.example .env        # then change DB_PASSWORD and SECRET_KEY
docker compose up --build
```

**Useful commands** (inside `backend`, using `.venv/Scripts/python` on Windows or `.venv/bin/python` elsewhere):

| Command | What it does |
|---|---|
| `python -m app.manage add-demo` | Adds sample reports, labelled as sample data on every page |
| `python -m app.manage remove-demo` | Removes them |
| `python -m app.manage make-moderator you@example.com` | Lets that account confirm or dismiss reported scams |
| `python -m app.manage export-feedback mistakes.tsv` | Saves messages people called wrong and agreed to share, ready to check and train on |
| `python -m app.telegram_bot` | Starts the Telegram bot (set `TELEGRAM_BOT_TOKEN` first) |
| `python -m app.engine.model` | Trains the model again and prints its scores |
| `python -m app.engine.evaluate tests/messages_unseen.tsv` | Scores the complete engine |
| `pytest` | Runs the tests (after `pip install -r requirements-dev.txt`) |

To change the website, install Node 22, then run `npm install` and `npm run dev` in `frontend`.

## How it works

```
Website ─┐                                   ┌─ PostgreSQL (reports, campaigns)
Telegram ├─ FastAPI ── detection engine      │
Your app ┘     │                             │
               └─ Redis Stream ── worker ────┘
                        │
Open pages ◄─ WebSocket ┴─ "new campaign" ──► Telegram alerts
```

1. **Clean** the text: undo look-alike letters and invisible characters used to dodge filters.
2. **Find** links, phone numbers and UPI IDs. Links are judged by their address and never opened.
3. **Match** more than 30 kinds of warning sign, each with a weight and a plain explanation.
4. **Support** them with a model (TF-IDF and logistic regression). Alone it can say "be careful", never "scam".
5. **Compare** with reported campaigns using MinHash fingerprints and an LSH index.

## Measured results

| What | Result |
|---|---|
| 30 unseen scam messages, first run | 21 warned, 3 more told to confirm first, 6 missed |
| 30 unseen genuine messages, first run | 27 cleared, 3 wrongly given a mild warning |
| Speed: 2 web processes, 2 processor cores, PostgreSQL and Redis | 316 checks per second, 95% under 49 ms |
| Report sent to processed | 95% under 16 ms |
| Automated tests | 72 for the backend (on SQLite and on PostgreSQL with Redis), 7 for the website |

The 60 messages were written after the engine and scored once. A few gaps they showed were then fixed, so the command prints a better number today. Quote the first-run number, because it is the honest one. They come from one author, so real results will differ. When you improve the engine with these messages, move them to the training data and write a new set, as was done with `messages_dev*.tsv`.

## Make it yours

Put your name, role and links in `frontend/src/site.ts`, then run `npm install` and `npm run build` in `frontend`. They appear on the About page and in the footer.

## Privacy and safety

- Checked messages are never saved. Only daily totals are.
- Reports lose names, phone numbers, UPI IDs, emails and long numbers before saving. Name removal is best effort.
- Phone numbers and UPI IDs are kept only as one-way codes, so they cannot be listed.
- A scam or contact is shown as reported only after three different people report it, or a moderator confirms it.
- "No known warning signs" is never shown as "safe".

## Known limits

- New scam scripts can get past it. It is a second opinion, not a guarantee.
- It reads text, not screenshots or voice calls.
- Detection is strongest in English, then Hindi and Hinglish. Telugu and Tamil messages get basic checks only, and the result says so.
- The Hindi, Telugu and Tamil wording has not been reviewed by a native speaker yet. Ask one to read it before you share the website widely.
- People on one shared network count as one reporter unless they log in.

## Mitra

Mitra is an original character, modelled and rendered in 3D with code. To change a pose or colour, edit `art/mitra.py`, then:

```
pip install bpy pillow numpy
python art/mitra.py renders hello look stop careful calm cheer      (add --fast for a quick preview)
python art/export.py renders frontend/src/assets
```

## Data credit

`backend/data/uci_sms.tsv` is the SMS Spam Collection by Almeida and Hidalgo (UCI Machine Learning Repository, CC BY 4.0). The Indian messages were written for this project.
