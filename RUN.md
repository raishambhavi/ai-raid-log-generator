# How to run the RAID Log Generator

Follow these steps **in order**. Run all commands from the project folder:  
`AI RAID log generator`

---

## What’s incorporated (and how to view the changes)

**Included in this project:**

- **Single RAID file** – All updates go to one `raid_log.xlsx`; no new file per transcript.
- **Team tab** – PM can list Name + Role (e.g. Developer, Scrum Master); transcript roles are resolved to names in the Owner column.
- **Formal note style** – Transcript is interpreted into formal, professional notes (no “hey”, “can you”, “you”); assignees go only in the Owner / Decision maker column.
- **Summary tab first** – Latest conversation summary so the team can pick up where they left off.

**How to view the changes:**

1. **In the app (see the behaviour)**  
   Run the app (Step 3 below), paste or upload a transcript (e.g. `samples/sample_transcript.txt` or `samples/sample_transcript_2.txt`), click **Parse transcript & update RAID log**, then open the **Download RAID log** tab and download the Excel file. In the file, check: **Summary** tab (formal summary), **Team** tab (optional names/roles), **Risks/Actions/Issues/Decisions** (formal descriptions, owners in the Owner column).

2. **In the code (see what was changed)**  
   - In Cursor’s file tree, open **`src/extractor.py`** and look for `FORMAL NOTE STYLE` and the formal-note instructions in the system prompt.  
   - Open **`app.py`** and check the caption under the transcript input about professional language.  
   - Right‑click a file → **Open Timeline** to see past versions and compare.

3. **Restart after code changes**  
   If you edit the code, stop the app (`Ctrl+C` in the terminal) and run `streamlit run app.py` again so changes are loaded.

---

## Step 1: Open the project folder in Terminal

- **Mac:** Open Terminal, then run:
  ```bash
  cd "/Users/shambhavirai/Desktop/Cursor Projects/AI RAID log generator"
  ```
- Or in Cursor: **Terminal → New Terminal** (it usually opens in the project folder).

---

## Step 2: Use the virtual environment (recommended)

If you already have a `.venv` folder in the project:

```bash
source .venv/bin/activate
```

You should see `(.venv)` at the start of your terminal line.

**If you don’t have `.venv` yet**, create it and install dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

*(On Windows use: `.venv\Scripts\activate`)*

---

## Step 3: Run the web app

```bash
streamlit run app.py
```

You should see something like:

```
  You can now view your Streamlit app in your browser.

  Local URL: http://localhost:8501
  Network URL: http://192.168.x.x:8501
```

---

## Step 4: Use the app in your browser

1. Your browser should open to **http://localhost:8501**. If not, open that URL manually.
2. You’ll see two tabs:
   - **Transcript input** – paste text or upload a file (.txt, .docx, .pdf), then click **Parse transcript & update RAID log**.
   - **Download RAID log** – download the Excel file after it’s been updated (or create an empty template first).

---

## Quick test (optional)

To test with the sample transcript from the command line (no browser):

```bash
python run.py samples/sample_transcript.txt -o raid_log.xlsx --no-ai
```

Then open `raid_log.xlsx` in Excel/Numbers to see the updated RAID log.

---

## Troubleshooting

| Problem | What to do |
|--------|------------|
| `streamlit: command not found` | Activate the venv: `source .venv/bin/activate`, then run `streamlit run app.py` again. Or use: `.venv/bin/streamlit run app.py` |
| `ModuleNotFoundError: No module named 'src'` | Make sure you’re in the project root (the folder that contains `app.py` and the `src` folder). Run the commands from there. |
| Port 8501 already in use | Use another port: `streamlit run app.py --server.port 8502` then open http://localhost:8502 |
| Changes not showing | Restart the app: press `Ctrl+C` in the terminal, then run `streamlit run app.py` again. |
