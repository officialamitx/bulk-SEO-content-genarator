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

## Put it online — PythonAnywhere (free, always-on)

The app is a standard Flask application and runs on PythonAnywhere as-is.

1. Push this folder to GitHub (done: `officialamitx/bulk-SEO-content-genarator`)
   and create a free account at **pythonanywhere.com**.
2. In PythonAnywhere open a **Bash console** and clone the repo:

   ```bash
   git clone https://github.com/officialamitx/bulk-SEO-content-genarator.git
   cd bulk-SEO-content-genarator
   pip3.10 install --user -r requirements.txt
   ```

3. Go to the **Web** tab -> **Add a new web app** -> **Manual configuration** ->
   **Python 3.10**.
4. In the **Code** section of the Web tab:
   * **Source directory**: `/home/<your-username>/bulk-SEO-content-genarator`
   * Click the **WSGI configuration file** link and replace its contents with:

     ```python
     import sys
     path = "/home/<your-username>/bulk-SEO-content-genarator"
     if path not in sys.path:
         sys.path.insert(0, path)
     from app import app as application
     ```

   * Save the file.
5. Click the green **Reload** button on the Web tab.

Your site is live at `https://<your-username>.pythonanywhere.com` — share that
link with everyone. Every future update is just `git pull` in the console and
another **Reload**.

### Other hosts (optional)

* **Render.com** — Web Service -> build `pip install -r requirements.txt`,
  start `gunicorn app:app`.
* **Railway.app** — Deploy from GitHub repo; it auto-detects Python and runs
  `gunicorn app:app`.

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
