# TPT Keyword Research Tool

A simple, beginner-friendly Flask demo that helps Teachers Pay Teachers (TPT) sellers find keywords with:
- TPT autocomplete suggestions
- Competition (number of listings on TPT)
- Google Trends demand (last 12 months)
- Opportunity Score (high = good)

## What’s included
- `app.py` — Flask app (search, table, export CSV)
- `requirements.txt` — Python packages
- `Procfile` — for Render / Heroku: `web: gunicorn app:app`

## Run locally
1. Create a virtual environment (recommended) and install requirements:
   ```bash
   pip install -r requirements.txt
   ```
2. Run:
   ```bash
   python app.py
   ```
3. Open `http://127.0.0.1:5000` in your browser.

## Deploy to Render (quick)
1. Push this repo to GitHub.
2. Create a new Web Service on Render and connect the repo.
3. Use build command: `pip install -r requirements.txt`
4. Use start command: `gunicorn app:app`
5. Deploy — Render will give you a public URL.

## Notes & troubleshooting
- Google Trends (pytrends) may be rate-limited. If you see zeros for demand, try again later or add caching.
- TPT scraping relies on their public pages and may break if TPT changes HTML. For production, consider caching and respectful scraping intervals.
- This demo is intended for testing and demos. If you plan commercial use, add error handling, caching, and terms-of-service checks.
