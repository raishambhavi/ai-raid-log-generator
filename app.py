"""
RAID Log web app: Transcript input tab (paste / upload), parse and update RAID log.
Run: streamlit run app.py
"""

import os
import tempfile
from pathlib import Path

import streamlit as st

# Project root for config and output. One fixed file for the RAID log – all updates append to it.
PROJECT_ROOT = Path(__file__).resolve().parent
RAID_LOG_FILE = (PROJECT_ROOT / "raid_log.xlsx").resolve()

ALLOWED_EXTENSIONS = (".txt", ".docx", ".pdf")


def get_transcript_from_ui(paste: str, uploaded_file) -> tuple[str | None, str | None]:
    """
    Get transcript text from either pasted content or uploaded file.
    Returns (transcript_text, error_message). One of them is None.
    """
    if uploaded_file is not None:
        suffix = Path(uploaded_file.name).suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS:
            return None, f"Unsupported file type: {suffix}. Use .txt, .docx, or .pdf"
        try:
            with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
                tmp.write(uploaded_file.getvalue())
                tmp.flush()
            tmp_path = Path(tmp.name)
            from src.parsers import load_transcript
            text = load_transcript(tmp_path)
            try:
                os.unlink(tmp_path)
            except OSError:
                pass
            return text, None
        except Exception as e:
            return None, str(e)
    if paste and paste.strip():
        return paste.strip(), None
    return None, "Paste transcript text above or upload a file (.txt, .docx, .pdf)."


def main():
    st.set_page_config(page_title="RAID Log | Transcript Input", layout="wide")
    st.title("RAID Log Generator")
    st.caption("Paste or upload a meeting transcript; new items are added to the same RAID log file.")

    # One fixed file – never create a new file per transcript; always update this one
    raid_path = RAID_LOG_FILE

    st.info(f"**RAID log file:** `{raid_path.name}` — All updates are added to this same file. If the file doesn’t exist yet, it will be created on first run; after that, every transcript only adds new rows.")

    tab_input, tab_download = st.tabs(["Transcript input", "Download RAID log"])

    with tab_input:
        st.subheader("Transcript input")
        st.markdown("**Paste** your transcript below or **upload** a file (Word, TXT, or PDF). Each time you parse, new summary and R/A/I/D rows are **appended** to the same RAID log.")
        st.caption("The app interprets the conversation and writes in **professional, formal language**—not verbatim transcript. For best results, enable **Use AI extraction** (requires OPENAI_API_KEY).")

        paste = st.text_area(
            "Paste transcript here",
            height=280,
            placeholder="Paste Co-pilot notes, meeting minutes, or any speech-to-text output here...",
            label_visibility="collapsed",
        )

        st.markdown("**Or upload a file**")
        uploaded = st.file_uploader(
            "Upload transcript",
            type=["txt", "docx", "pdf"],
            label_visibility="collapsed",
        )
        if uploaded:
            st.info(f"Uploaded: **{uploaded.name}** ({len(uploaded.getvalue())} bytes)")

        col1, col2 = st.columns(2)
        with col1:
            meeting_title = st.text_input("Meeting title (optional)", placeholder="e.g. Weekly client sync – Phase 2")
            meeting_date = st.text_input("Meeting date (optional, YYYY-MM-DD)", placeholder="Leave blank for today")
        with col2:
            use_ai = st.checkbox("Use AI extraction (requires OPENAI_API_KEY)", value=True)

        if st.button("Parse transcript & update RAID log", type="primary", use_container_width=True):
            transcript, err = get_transcript_from_ui(paste, uploaded)
            if err:
                st.error(err)
            elif not transcript:
                st.warning("No transcript provided.")
            else:
                with st.spinner("Parsing transcript and updating RAID log..."):
                    try:
                        from src.update_raid import update_raid_from_transcript
                        extracted = update_raid_from_transcript(
                            transcript,
                            raid_path,
                            use_ai=use_ai,
                            meeting_date=meeting_date or "",
                            meeting_title=meeting_title or "",
                        )
                        st.success("RAID log updated. New rows were added to the same file.")
                        st.markdown(f"""
                        **Added this run:** Summary 1 row · Risks {len(extracted.risks)} · Actions {len(extracted.actions)} · Issues {len(extracted.issues)} · Decisions {len(extracted.decisions)}
                        """)
                        st.session_state["raid_updated_path"] = str(raid_path)
                    except Exception as e:
                        st.error(f"Update failed: {e}")
                        import traceback
                        st.code(traceback.format_exc())

    with tab_download:
        st.subheader("Download RAID log")
        path = st.session_state.get("raid_updated_path") or str(raid_path)
        p = Path(path).resolve()
        if p.exists():
            with open(p, "rb") as f:
                st.download_button(
                    "Download RAID log (Excel)",
                    data=f.read(),
                    file_name=p.name,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )
            st.caption(f"Same file every time: `{p}`")
        else:
            st.warning("No RAID log file yet. Use **Transcript input** to paste or upload a transcript, then click **Parse transcript & update RAID log**. The file will be created on first run; after that, every parse adds to it.")
            if st.button("Create empty RAID template", use_container_width=True):
                if p.exists():
                    st.error("RAID log already exists. Use **Parse transcript** to add to it; do not overwrite.")
                else:
                    try:
                        from src.raid_log import load_config, create_new_workbook
                        config = load_config()
                        create_new_workbook(config, p)
                        st.session_state["raid_updated_path"] = str(p)
                        st.success("Empty RAID template created. You can download it below. Future parses will add to this file.")
                        st.rerun()
                    except Exception as e:
                        st.error(str(e))


if __name__ == "__main__":
    main()
