"""
Update RAID log from a meeting transcript (file or text).
Creates the Excel file if it does not exist; otherwise appends new rows.
"""

from pathlib import Path
from typing import Optional

from .raid_log import (
    load_config,
    create_new_workbook,
    ensure_team_sheet_exists,
    load_team_mapping,
    resolve_owner,
    append_summary_row,
    append_risk,
    append_action,
    append_issue,
    append_decision,
)
from .parsers import load_transcript
from .extractor import extract, ExtractedRAID


def update_raid_from_transcript(
    transcript_source: str | Path,
    raid_excel_path: str | Path,
    *,
    config_path: Optional[Path] = None,
    use_ai: bool = True,
    meeting_date: str = "",
    meeting_title: str = "",
) -> ExtractedRAID:
    """
    Load transcript from file or string, extract RAID items, and update the Excel RAID log.
    - If raid_excel_path does not exist, a new workbook is created.
    - Summary is appended to the first tab; new risks, actions, issues, decisions to their tabs.
    - Dates and last_updated are set automatically.
    """
    raid_path = Path(raid_excel_path).resolve()
    config = load_config(config_path)
    transcript = load_transcript(transcript_source)
    extracted = extract(transcript, use_ai=use_ai)

    if not raid_path.exists():
        create_new_workbook(config, raid_path)
    ensure_team_sheet_exists(raid_path, config)
    team_mapping = load_team_mapping(raid_path, config)

    # Summary (first tab) – conversation continuity
    append_summary_row(
        raid_path,
        config,
        meeting_date=meeting_date,
        meeting_title=meeting_title,
        summary=extracted.summary.summary or "See transcript.",
        key_discussion_points=extracted.summary.key_discussion_points,
        decisions_made=extracted.summary.decisions_made,
        open_items=extracted.summary.open_items,
        next_steps=extracted.summary.next_steps,
        next_meeting=extracted.summary.next_meeting,
    )

    for r in extracted.risks:
        append_risk(
            raid_path,
            config,
            r.description,
            category=r.category,
            impact=r.impact,
            likelihood=r.likelihood,
            mitigation=r.mitigation,
            owner=resolve_owner(r.owner, team_mapping),
        )
    for a in extracted.actions:
        append_action(
            raid_path,
            config,
            a.description,
            owner=resolve_owner(a.owner, team_mapping),
            due_date=a.due_date,
            priority=a.priority,
            related_to=a.related_to,
        )
    for i in extracted.issues:
        append_issue(
            raid_path,
            config,
            i.description,
            impact=i.impact,
            category=i.category,
            owner=resolve_owner(i.owner, team_mapping),
            resolution=i.resolution,
            escalation=i.escalation,
        )
    for d in extracted.decisions:
        append_decision(
            raid_path,
            config,
            d.description,
            rationale=d.rationale,
            decision_maker=resolve_owner(d.decision_maker, team_mapping),
        )

    return extracted
