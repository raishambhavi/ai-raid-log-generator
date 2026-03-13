#!/usr/bin/env python3
"""
CLI: Update RAID log from a meeting transcript.
Usage:
  python run.py transcript.txt
  python run.py meeting_notes.docx --output raid_log.xlsx
  python run.py transcript.txt --no-ai
  python run.py transcript.txt --create-only  # only create empty RAID template
"""

import argparse
from pathlib import Path

from src.raid_log import load_config, create_new_workbook
from src.update_raid import update_raid_from_transcript


def main():
    parser = argparse.ArgumentParser(
        description="Update RAID log from meeting transcript (Co-pilot, notes, speech-to-text)."
    )
    parser.add_argument(
        "transcript",
        nargs="?",
        help="Path to transcript file (.txt, .docx) or paste path to text file.",
    )
    parser.add_argument(
        "-o", "--output",
        default="raid_log.xlsx",
        help="Output Excel RAID log path (default: raid_log.xlsx).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to raid_columns.yaml (default: config/raid_columns.yaml).",
    )
    parser.add_argument(
        "--no-ai",
        action="store_true",
        help="Use rule-based extraction only (no OpenAI).",
    )
    parser.add_argument(
        "--meeting-date",
        default="",
        help="Meeting date (YYYY-MM-DD). Default: today.",
    )
    parser.add_argument(
        "--meeting-title",
        default="",
        help="Meeting title or context.",
    )
    parser.add_argument(
        "--create-only",
        action="store_true",
        help="Only create/overwrite empty RAID Excel template; do not process transcript.",
    )
    args = parser.parse_args()

    if args.create_only:
        config = load_config(args.config)
        create_new_workbook(config, Path(args.output))
        print(f"Created RAID template: {args.output}")
        return

    if not args.transcript:
        parser.error("transcript file or path is required (unless --create-only).")

    extracted = update_raid_from_transcript(
        args.transcript,
        args.output,
        config_path=args.config,
        use_ai=not args.no_ai,
        meeting_date=args.meeting_date,
        meeting_title=args.meeting_title,
    )
    print(f"Updated RAID log: {args.output}")
    print(f"  Summary: 1 row | Risks: {len(extracted.risks)} | Actions: {len(extracted.actions)} | Issues: {len(extracted.issues)} | Decisions: {len(extracted.decisions)}")


if __name__ == "__main__":
    main()
