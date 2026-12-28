<p align="center">
  <img src="static/logo.jpg" alt="BSS Central Public School Logo" width="140" />
</p>

# BSS Central Public School — School Management System

Your Tkinter + MySQL School Management System has been converted into a responsive **Python Flask + SQLite** web app for **BSS Central Public School**, with both an editable portal and a strict view-only preview link!

**Live Demo (Editable):** https://school-management-system-kappa-lac.vercel.app  
**Live Demo (View-Only):** https://school-management-readonly.vercel.app (set `READ_ONLY=1` to hide all forms/actions and block `POST`/`PUT`/`DELETE` with HTTP `403`)

## Features
- **Dashboard**: Live counts for Students, Teachers, Attendance, Fees, and Examinations, plus Attendance Overview, Fee Collection Summary, and Recent Exam Results.
- **Full CRUD Management**: Add, Edit (click any row or click **Edit**), Delete (with confirmation modal), Live Search, and **Export CSV** for all 5 tables.
- **Smart Forms**: Date pickers, student dropdowns showing name & class, status selectors, and inline validation.
- **Zero-Setup Database**: Automatically creates `school_management.db` (SQLite) locally — or `/tmp/school_management.db` on Vercel serverless — and seeds sample school data on first run. Use **Reset Demo Data** in the sidebar anytime to restore the original sample data.
- **Original Schema Kept**: Your MySQL table definitions are saved in `schema_mysql.sql` (without passwords).

## Project Structure
- `app.py` — Flask server, REST API routes, validation, CSV export
- `database.py` — SQLite schema, sample seed data, connection manager
- `api/index.py` & `vercel.json` — Vercel serverless deployment config
- `templates/index.html` — Dashboard and management UI template
- `static/style.css` & `static/app.js` — Responsive styling and client logic
- `schema_mysql.sql` — Original MySQL schema (reference only, no credentials)
- `render.yaml`, `Procfile`, `requirements.txt` — Render / Python deployment files

---

## 1. Run Locally in VS Code

Open the terminal inside this folder and run:

```powershell
.\.venv\Scripts\python.exe app.py
```

(If you haven't created `.venv` yet: `python -m venv .venv`, then `pip install -r requirements.txt`, then `python app.py`.)

Then open **http://127.0.0.1:5000** in your browser.

---

## 2. Turn It Into a Free Shareable Link

### Option A: Render (Recommended — Free & Automatic)
1. Create a free account at [github.com](https://github.com) and push this folder to a **new repository** (`.gitignore` already excludes `.venv/` and `.db`).
   ```bash
   git init
   git add .
   git commit -m "Initial School Management web app"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
2. Sign in at [render.com](https://render.com) with GitHub.
3. Click **New +** &rarr; **Blueprint** (or **Web Service**) and pick your repository.
4. `render.yaml` configures everything automatically (`pip install -r requirements.txt` and `gunicorn app:app`).
5. Click **Create / Deploy**. After ~1–2 minutes, Render gives you a shareable link like:
   `https://school-management-system-xxxx.onrender.com`

> **Tip:** On Render's free tier, the server sleeps when idle (first open may take ~30 seconds) and SQLite files reset on redeploy — which is great for demos, and you can also hit **Reset Demo Data** anytime.

### Option B: PythonAnywhere (Free & Keeps SQLite Saved)
1. Create a free account at [pythonanywhere.com](https://www.pythonanywhere.com).
2. Upload the project files (`app.py`, `database.py`, `requirements.txt`, `templates/`, `static/`) into `/home/<username>/school-app`.
3. In the **Web** tab, click **Add a new web app** &rarr; **Manual configuration** &rarr; Python 3.12.
4. Edit the WSGI file to point to your `app.py`:
   ```python
   import sys
   sys.path.insert(0, '/home/<username>/school-app')
   from app import app as application
   ```
5. Click **Reload** — your permanent shareable link is `https://<username>.pythonanywhere.com`.

---

## Security Note
Your earlier `database.py` snippet contained a hardcoded MySQL password. **Do not** push real database passwords to GitHub or share them publicly. If you switch back to MySQL later, store credentials in environment variables (e.g., a `.env` file, which is already in `.gitignore`) and consider changing the password you pasted earlier.
