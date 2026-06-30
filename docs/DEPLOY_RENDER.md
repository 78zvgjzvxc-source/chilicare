# Deploying ChiliCare to Render 🚀

ChiliCare is a **Flask + MySQL** app. Render hosts the **Flask web service** for
free, but **Render has no MySQL database** (only PostgreSQL). So the database has
to live somewhere else. The easiest combo that needs **no rewrite** is:

> **Web app → Render**  +  **MySQL database → Railway** (free, gives you `root`)

Everything below assumes that combo. (Alternatives at the bottom.)

The deployment files are already prepared for you:
- `requirements.txt` now includes **gunicorn** (the production web server)
- `Procfile` → `web: gunicorn app:app --bind 0.0.0.0:$PORT`
- `core/db.py` bootstrap now tolerates managed hosts that pre-create the DB

---

## Step 1 — Put `chilicare/` on GitHub

Render deploys from a Git repo. Push **the `chilicare` folder** as its own repo
(not the whole `project ISP543` folder — you don't want `venv/` or `just-to-keep/`).

```bash
cd "project ISP543/chilicare"
git init
git add .
git commit -m "ChiliCare expert system"
```

Create an empty repo on github.com (e.g. `chilicare`), then:

```bash
git remote add origin https://github.com/<your-username>/chilicare.git
git branch -M main
git push -u origin main
```

> `.gitignore` already excludes `venv/`, `.env`, `__pycache__/` — good, those
> stay off GitHub.

---

## Step 2 — Create a free MySQL database on Railway

1. Go to **railway.app** → sign in with GitHub.
2. **New Project → Provision MySQL**.
3. Open the MySQL service → **Variables** (or **Connect**) tab. Copy these five
   values — you'll paste them into Render in Step 3:

   | Railway variable | Use as Render variable |
   |------------------|------------------------|
   | `MYSQLHOST`      | `MYSQL_HOST`           |
   | `MYSQLPORT`      | `MYSQL_PORT`           |
   | `MYSQLUSER`      | `MYSQL_USER`           |
   | `MYSQLPASSWORD`  | `MYSQL_PASSWORD`       |
   | `MYSQLDATABASE`  | `MYSQL_DB`             |

   > Use the **public** host/port (the `...proxy.rlwy.net` one), **not** the
   > internal `mysql.railway.internal` — Render connects from outside Railway.

---

## Step 3 — Create the Render web service

1. Go to **render.com** → **New → Web Service** → connect your GitHub `chilicare` repo.
2. Fill in:
   - **Language / Runtime:** Python 3
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT`
   - **Instance Type:** Free
   - **Root Directory:** *(leave blank if the repo root is the `chilicare`
     folder; set it to `chilicare` if you pushed the whole `project ISP543`)*
3. Click **Advanced → Add Environment Variable** and add these (values from Step 2):

   ```
   MYSQL_HOST       = <Railway public host>
   MYSQL_PORT       = <Railway public port>
   MYSQL_USER       = root
   MYSQL_PASSWORD   = <Railway password>
   MYSQL_DB         = railway            # whatever MYSQLDATABASE was
   SECRET_KEY       = <any long random string>
   ADMIN_PASSWORD   = <your admin password>
   ANTHROPIC_API_KEY= <optional — leave blank to disable the AI chat>
   ```
4. **Create Web Service.** Render installs the deps and starts gunicorn.

On first boot the app auto-creates its tables and seeds the knowledge base in the
Railway database (you'll see `[OK] Connected to MySQL and ready` in the Render logs).

When the log shows **"Your service is live"**, open the
`https://<your-app>.onrender.com` URL. Done. ✅

---

## After it's live

- **Admin editor:** `https://<your-app>.onrender.com` → Admin tab → log in with
  the `ADMIN_PASSWORD` you set.
- **AI assistant:** only works if you set `ANTHROPIC_API_KEY`; everything else
  works without it.
- **Free-tier sleep:** the free Render service spins down after ~15 min of no
  traffic and takes ~30–50 s to wake on the next visit. Fine for a demo/marking.
- **Updates:** `git push` to GitHub → Render redeploys automatically.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| Page loads but "Could not connect to MySQL" | Re-check the 5 `MYSQL_*` env vars; make sure you used Railway's **public** host/port, not the `.internal` one. |
| Build fails on `gunicorn` | Confirm `gunicorn` is in `requirements.txt` (it is now). |
| "Unknown database" | `MYSQL_DB` must match the database name Railway created (often `railway`). |
| App starts then crashes | Check **Logs** in Render — usually a missing/typo'd env var. |

---

## Alternatives

- **Easiest of all — host everything on Railway.** Railway can run the Flask app
  *and* the MySQL DB in one project (add the same env vars + start command
  `gunicorn app:app --bind 0.0.0.0:$PORT`). No cross-host wiring.
- **Other free MySQL hosts:** Aiven, Clever Cloud, TiDB Cloud Serverless — all
  work with the tolerant bootstrap, but most **require SSL** and pre-create the
  database, so they need a bit more fiddling than Railway.
- **Stay 100% on Render (PostgreSQL):** only if you migrate the data layer from
  MySQL to Postgres (swap `mysql-connector-python` for `psycopg`, adjust
  `schema.sql` dialect). That's a code rewrite — not recommended just to deploy.
