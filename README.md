# CardVault - business card scanner

Upload a visiting card -> an online AI model reads every field -> saved in a SQL database -> **Show** opens the saved record (loaded from the DB).
Light and dark theme, mobile friendly, no model downloads.

## Run

**Backend (FastAPI)**
```bash
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # add ANTHROPIC_API_KEY (or OPENAI_/GEMINI_ key)
uvicorn backend.app.main:app --reload                 # http://localhost:8000
```

**Frontend (Next.js + React + TypeScript)** - needs Node 18.18+
```bash
cd frontend
npm install
npm run dev          # development: http://localhost:3000  (talks to the API on :8000)
npm run build        # production: creates frontend/out, which FastAPI then serves at http://localhost:8000
```
API docs: /docs  |  Database page: /database/
Docker + PostgreSQL (builds the frontend too): `docker compose up --build`

## How accuracy is achieved
1. Image is auto-rotated, small photos are upscaled and given gentle contrast.
2. Model reads the card with a strict schema (Claude tool-use / OpenAI JSON / Gemini JSON).
3. **Verify pass**: the model re-checks its own draft against the image, digit by digit (`VERIFY_PASS=true`).
4. Normalizer: phone numbers validated and formatted (libphonenumber), emails/URLs cleaned, duplicates removed, labels mapped (Cell/Mob/Tel/UAN/Fax/WhatsApp ...).
5. Anything unclear is flagged **"Please double-check"** in the UI instead of being silently saved wrong.

## Architecture
```
frontend (Next.js / React / TypeScript, static export) -> FastAPI -> services -> SQLAlchemy -> SQLite / PostgreSQL
                                     |
                                     +-> extraction/: Claude | OpenAI | Gemini  (+ normalizer)
```
Tables: `cards` (fields, `extra` JSON, `review` flags, image, confidence) and `contact_points` (any number of phones / emails / websites / social per card).

## API
POST /api/cards/scan - GET /api/cards?q=&sort= - GET/PATCH/DELETE /api/cards/{id} - GET /api/cards/{id}/vcard - GET /api/cards/export.csv - GET /api/stats - GET /api/db/overview - POST /api/db/query (read-only) - GET /api/health

## Tests
`python -m pytest backend/tests -q`
