# AI RAID Log Generator

Automatically update a **RAID log** (Risks, Actions, Issues, Decisions) from meeting transcripts—e.g. Microsoft Co-pilot meeting notes, speech-to-text output, or any text/Word document.

**Quick run (web app):** From the project folder, run `source .venv/bin/activate` then `streamlit run app.py`. Open the URL shown (e.g. http://localhost:8501). See **[RUN.md](RUN.md)** for full step-by-step instructions.

## Get it from GitHub

```bash
git clone https://github.com/YOUR_USERNAME/ai-raid-log-generator.git
cd ai-raid-log-generator
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Then open **http://localhost:8501** in your browser. Optional: copy `.env.example` to `.env` and set `OPENAI_API_KEY` for AI-powered extraction.

## Features

- **Excel-based RAID log** with customizable columns (edit `config/raid_columns.yaml` to match your company format).
- **Five tabs**: **Summary** (conversation continuity), **Risks**, **Actions**, **Issues**, **Decisions**.
- **Input**: Meeting transcript from `.txt`, `.docx`, `.pdf`, or raw text (paste or upload in the web app).
- **Auto-fill**: Date raised, last updated, IDs (R-001, A-001, etc.), and optional AI extraction of R/A/I/D from the transcript.
- **Summary tab first** so the team can see the latest conversation and where to pick up next.

## Quick start

1. **Install dependencies**  
   Using a virtual environment is recommended:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Web app (Transcript input tab)**  
   Paste, upload (Word, TXT, PDF), then parse and update the RAID log:
   ```bash
   streamlit run app.py
   ```
   Open the **Transcript input** tab to paste or upload, then click **Parse transcript & update RAID log**. Use **Download RAID log** to get the Excel file.

3. **Create a new RAID template (optional)**  
   If you don’t have an Excel file yet:
   ```bash
   python run.py --create-only -o raid_log.xlsx
   ```

4. **Update from a transcript (CLI)**
   ```bash
   python run.py path/to/transcript.txt -o raid_log.xlsx
   python run.py meeting_notes.docx --meeting-title "Sprint 12 Review"
   ```

5. **Without AI** (rule-based extraction only):
   ```bash
   python run.py transcript.txt --no-ai
   ```

## Customizing columns (company format)

Edit **`config/raid_columns.yaml`** to match your organization’s RAID format:

- **team**: Name, Role, Email, Notes. PM fills this so that when a transcript mentions only a role (e.g. “the developer”, “scrum master”), the Owner / Decision Maker columns are filled with the matching person’s name. Use Scrum-style roles: Product Owner, Project Manager, Developer, Tester, Scrum Master, Stakeholder, Client, etc.
- **summary**: Meeting date, summary, key discussion points, decisions made, open items, next steps, next meeting, last updated.
- **risks**: ID, description, category, impact (H/M/L), likelihood, risk score, mitigation, owner, status, due date, date raised, last updated.
- **actions**: ID, description, owner, due date, status, priority, related to (Risk/Issue ID), date raised, last updated.
- **issues**: ID, description, impact, category, owner, status, resolution, due date, date raised, escalation, RAG status, last updated.
- **decisions**: ID, decision, rationale, decision maker, date made, status, related items, last updated.

You can add or remove columns per tab; column order in the YAML is the order in Excel. Change `header` and `width` as needed.

## Input formats

| Format   | Supported |
|----------|-----------|
| `.txt`   | Yes       |
| `.docx`  | Yes       |
| `.pdf`   | Yes       |
| `.doc`   | No (save as .docx or export to .txt) |
| Raw text | Paste in web app or use via API/script |

## AI extraction (optional)

- Set **`OPENAI_API_KEY`** in your environment or in a `.env` file (copy from `.env.example`).  
- With the key set, the tool uses OpenAI to extract summary, risks, actions, issues, and decisions from the transcript.  
- If the key is not set or you use `--no-ai`, a built-in rule-based extractor is used (keyword/sentence patterns).

## Programmatic use

```python
from pathlib import Path
from src.update_raid import update_raid_from_transcript

# From file
update_raid_from_transcript(
    "meeting_transcript.txt",
    "raid_log.xlsx",
    meeting_title="Client sync – Phase 2",
)

# From string (e.g. Co-pilot output in memory)
update_raid_from_transcript(
    "We agreed to move the launch to March. John will send the report by Friday...",
    "raid_log.xlsx",
    use_ai=True,
)
```

## Project structure

```
├── config/
│   └── raid_columns.yaml   # Column definitions (edit for your format)
├── src/
│   ├── raid_log.py         # Excel create/append
│   ├── parsers.py          # .txt, .docx, .pdf, text input
│   ├── extractor.py        # AI + rule-based extraction
│   └── update_raid.py      # End-to-end update flow
├── app.py                  # Web UI: Transcript input (paste/upload) + Download RAID log
├── run.py                  # CLI
├── requirements.txt
├── .env.example
└── README.md
```

## Industry alignment

The default structure follows common consulting and technology practice:

- **Risks**: Impact × Likelihood, category, mitigation, owner.
- **Issues**: Impact, status (e.g. Raised → In Action → Closed), resolution, RAG, escalation.
- **Actions**: Owner, due date, priority, link to Risk/Issue.
- **Decisions**: Rationale, decision maker, date, link to related items.
- **Summary**: One place for “what was discussed and what’s next” for handover and continuity.

Run from the project root so `config/` and `src/` resolve correctly.
