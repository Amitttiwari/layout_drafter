# Automated Layout & Drafting System

A complete end-to-end Python system that:
1. Takes an unstructured architectural brief
2. Parses into structured room requirements via Claude API
3. Generates a zoned floor plan layout using a rule-based spatial logic
4. Exports as a valid DXF file

## Usage
1. Setup Python 3.11 environment.
2. `pip install -r requirements.txt`
3. Copy `.env.example` to `.env` and set `ANTHROPIC_API_KEY`.
4. Run server: `uvicorn app.main:app --reload --port 8000`
5. Open `http://localhost:8000/` in your browser.
