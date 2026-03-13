# Upload this project to GitHub

Follow these steps to put the web app on GitHub so others can clone and run it.

---

## 1. Create a new repository on GitHub

1. Go to [github.com](https://github.com) and sign in.
2. Click **+** (top right) → **New repository**.
3. Choose a name (e.g. `ai-raid-log-generator`).
4. Set visibility to **Public** if you want anyone to see it.
5. **Do not** add a README, .gitignore, or license (this project already has them).
6. Click **Create repository**.

---

## 2. Initialise Git and push from your machine

Open Terminal, go to the project folder, then run:

```bash
cd "/Users/shambhavirai/Desktop/Cursor Projects/AI RAID log generator"

# Initialise Git (if not already)
git init

# Add all files (respects .gitignore: no .venv, .env, raid_log.xlsx)
git add .
git status   # optional: check what will be committed

# First commit
git commit -m "Initial commit: AI RAID Log Generator web app"

# Add your GitHub repo as remote (replace YOUR_USERNAME and REPO_NAME with yours)
git remote add origin https://github.com/YOUR_USERNAME/REPO_NAME.git

# Push (main branch)
git branch -M main
git push -u origin main
```

Use your actual GitHub username and repository name in the `git remote add` line.  
If GitHub asks for credentials, use a **Personal Access Token** (Settings → Developer settings → Personal access tokens) instead of your password.

---

## 3. Share the repo

- Repo URL: `https://github.com/YOUR_USERNAME/REPO_NAME`
- Others can **clone** and run locally (see README “Get it from GitHub”).
- To run the app in the cloud (e.g. Streamlit Community Cloud), see [Streamlit’s docs](https://docs.streamlit.io/streamlit-community-cloud/get-started/deploy-an-app).

---

## What gets uploaded (and what doesn’t)

- **Included:** All source code (`app.py`, `src/`, `config/`, `run.py`), `requirements.txt`, README, samples, `.env.example`, `.gitignore`.
- **Excluded (by .gitignore):** `.venv/`, `.env`, `raid_log.xlsx`, `__pycache__/`, `.DS_Store`. So secrets and local data stay off GitHub.
