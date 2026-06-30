# How to Run ChiliCare 🌶

ChiliCare is a chili-plant **disease diagnosis & prevention expert system**.
It runs as one small Python (Flask) web server with a MySQL database, and you
use it in your web browser. No internet is required to run it (except the
optional AI assistant).

Follow the steps below exactly.

---

## 1. Install the two things you need (once per computer)

1. **Python 3.10 or newer** — https://www.python.org/downloads/
   - ⚠️ During installation, **tick the box "Add python.exe to PATH"**, then click Install.
2. **XAMPP** (this gives you MySQL) — https://www.apachefriends.org/download.html
   - Install it with the default options.

That's it. You do **not** need Node.js or anything else.

---

## 2. Start the database (MySQL)

1. Open **XAMPP Control Panel**.
2. Click **Start** on the **MySQL** row.
3. Wait until it turns **green** and shows a port number (3306).

> Leave XAMPP open. MySQL must be running the whole time you use ChiliCare.

---

## 3. Start ChiliCare

### Easy way (recommended)
1. Open the **`chilicare`** folder.
2. **Double-click `start.bat`**.
3. The first time, it will set itself up (this takes 1–3 minutes — just wait).
4. Your browser opens automatically at **http://127.0.0.1:5000**.
   - If you see an error page, wait 2 seconds and **refresh** (the server needs a moment).

Keep the black window open while you use ChiliCare.

### Manual way (if you prefer typing commands)
Open a terminal **inside the `chilicare` folder** and run, one line at a time:

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then open **http://127.0.0.1:5000** in your browser.

---

## 4. Using the system

- **Diagnose (Mode B)** — your plant is sick: answer the symptom sections to get the disease + treatment.
- **Prevention (Mode A)** — plan ahead: answer about soil, season, drainage to get your risk + actions.
- **Full Assessment (Mode C)** — do both at once and get one combined report.
- **Demo buttons** — fill a sample case automatically (great for showing the system quickly).
- **Facts & Rules button** — see live which facts and rules the engine is using.
- **Admin tab** — edit the knowledge base. Password: **`admin123`**.

The database (`chilicare_db`) is created and filled with all the rules
**automatically the first time you run it** — you don't need to import anything.

---

## 5. Stopping the system

- Close the black `start.bat` window (or press **Ctrl + C** inside it).
- In XAMPP, click **Stop** on MySQL when you're done.

---

## 6. Troubleshooting

| Problem | Fix |
|---|---|
| "Could not connect to MySQL" in the window | You forgot step 2 — open XAMPP and **Start MySQL**, then run `start.bat` again. |
| `start.bat` errors right after copying the folder | Delete the **`venv`** folder inside `chilicare`, then double-click `start.bat` again (it will rebuild). |
| "Python was not found" | Python isn't installed or "Add to PATH" wasn't ticked — reinstall Python and tick that box. |
| Browser shows "can't reach this page" | Wait 2–3 seconds for the server to start, then refresh. Make sure the black window is still open. |
| Port 5000 already in use | Close other apps using it, or stop any other `start.bat` window that's already running. |
| AI chat says "not configured" | That's normal — the AI assistant is optional. Everything else works without it. |

---

## Folder layout (so you know where things are)

```
chilicare/
├─ app.py            <- the program you run (entry point)
├─ start.bat         <- double-click this to launch
├─ requirements.txt  <- the Python packages it needs
├─ .env.example      <- optional settings (copy to ".env" to change them)
├─ templates/        <- the web page (index.html)
├─ static/           <- styles, JavaScript, and the semantic-network page
├─ core/             <- application logic (config, database, login, the rule engines)
├─ knowledge/        <- the knowledge base (facts, diseases, rules) + schema.sql
├─ tools/            <- developer scripts (report + diagram generators)
└─ docs/             <- this guide + the semantic-network image
```

You only ever need to run **`start.bat`** (or `app.py`). To rebuild the report or
re-seed the database from the command line (rarely needed), run these **from the
`chilicare` folder**:

```
python -m tools.generate_report        (rebuild the Word report)
python -m tools.make_semantic_network  (rebuild Figure 2.2.1)
python -m knowledge.seed               (reload the knowledge base)
```

---

## Note for whoever shares this folder

Before zipping the folder to send it, **delete these so it stays small and works on any PC**:
- `chilicare/venv/`  (it is rebuilt automatically by `start.bat`)
- any `__pycache__` folders

The receiver just needs Python + XAMPP (Section 1) and then `start.bat` (Section 3).
