# Bulk Content Generator — Web Edition

The same template-based generator as the Windows desktop app, running in any
browser. One fixed Title 1, multiple keywords, one fixed paragraph — one PDF
file per keyword, with the same navy styling and the same rules:

* Filename = `{Title 1}{Keyword}.pdf` (no separator; invalid characters replaced)
* PDF Title metadata = `{Title 1}{Keyword}` (no separator)
* Visible heading = `{Title 1} {Keyword}` (one space)
* Paragraph = the exact original text, never modified
* Duplicates get `(1)`, `(2)`… suffixes; nothing is overwritten

Users download a **ZIP with one PDF per keyword** (or a single combined PDF).

## Project structure

```
bulk content for webpage/
    app.py                  # Flask server
    core/
        content_generator.py
        pdf_exporter.py     # same styling as the desktop app (US Letter, navy)
        file_manager.py     # TXT/CSV keyword import
    templates/index.html
    static/css/style.css
    static/js/app.js
    assets/fonts/           # DejaVu Sans (bundled, licensed)
    requirements.txt
    README.md
```

## Run locally

Requires Python 3.10+:

```bat
cd "E:\bulk content for webpage"
pip install -r requirements.txt
python app.py
```

Open **http://localhost:5000** in your browser.

## Put it online (free options)

The app is a standard Flask application and works on every host that runs
Python. Easiest routes:

### Option 1 — Render.com (free tier, ~5 minutes)

1. Push this folder to a GitHub repository (upload the files via github.com,
   drag & drop works).
2. Sign up at **render.com** → **New +** → **Web Service** → connect the repo.
3. Settings:
   * Runtime: **Python 3**
   * Build command: `pip install -r requirements.txt`
   * Start command: `gunicorn app:app`
4. Click **Create Web Service** — you get a public URL like
   `https://bulk-content-generator.onrender.com` to share with everyone.

### Option 2 — Railway.app

1. Push to GitHub, sign in at **railway.app** → **New Project** → **Deploy from
   GitHub repo**. Railway auto-detects Python and runs `gunicorn app:app`
   (uses the `PORT` environment variable automatically).

### Option 3 — PythonAnywhere

1. Create a free account, upload the folder under **Files**.
2. **Web** tab → **Add a new web app** → **Flask** → point it to `app.py`.
3. Install requirements from a console:
   `pip install --user -r requirements.txt`.

### Option 4 — Hugging Face Spaces (Docker)

1. Create a Space → **Docker** template.
2. Add a `Dockerfile`:

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 7860
CMD gunicorn app:app --bind 0.0.0.0:7860
```

## Notes

* All user text is XML-escaped; Unicode/Spanish characters and special
  symbols are supported (DejaVu Sans bundled; rare glyphs fall back to
  Arial Unicode MS / Segoe UI Symbol when the server runs on Windows).
* Settings persist in the user's browser (localStorage).
* The desktop app in `E:\content genarator\bulk_content_generator` is
  completely separate and untouched.
