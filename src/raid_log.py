"""
RAID Log Excel generator and updater.
Creates/updates an Excel workbook with Summary, Risks, Actions, Issues, Decisions tabs.
Column layout is driven by config/raid_columns.yaml.
"""

from pathlib import Path
from datetime import datetime
from typing import Any

import yaml
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.utils import get_column_letter


def load_config(config_path: Path | None = None) -> dict:
    """Load RAID column configuration from YAML."""
    if config_path is None:
        config_path = Path(__file__).resolve().parent.parent / "config" / "raid_columns.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def _header_style():
    return {
        "font": Font(bold=True),
        "alignment": Alignment(horizontal="center", vertical="center", wrap_text=True),
        "fill": PatternFill(start_color="366092", end_color="366092", fill_type="solid"),
    }


def _thin_border():
    return Border(
        left=Side(style="thin"),
        right=Side(style="thin"),
        top=Side(style="thin"),
        bottom=Side(style="thin"),
    )


def _apply_header_style(ws, row: int, num_cols: int):
    for col in range(1, num_cols + 1):
        cell = ws.cell(row=row, column=col)
        for key, value in _header_style().items():
            setattr(cell, key, value)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.border = _thin_border()


def _set_column_widths(ws, columns: list):
    for i, col_def in enumerate(columns, start=1):
        w = col_def.get("width", 15)
        ws.column_dimensions[get_column_letter(i)].width = min(max(w, 8), 60)


def create_new_workbook(config: dict, output_path: Path) -> None:
    """Create a new RAID log Excel workbook with all tabs and headers."""
    wb = Workbook()
    tab_order = ["summary", "team", "risks", "actions", "issues", "decisions"]
    first = True
    for tab_key in tab_order:
        if tab_key not in config:
            continue
        tab_cfg = config[tab_key]
        cols = tab_cfg.get("columns", [])
        headers = [c["header"] for c in cols]
        if first:
            ws = wb.active
            first = False
        else:
            ws = wb.create_sheet(title=tab_key.capitalize(), index=wb.index(ws) + 1)
        ws.title = tab_key.capitalize()
        for col_idx, header in enumerate(headers, start=1):
            ws.cell(row=1, column=col_idx, value=header)
        _apply_header_style(ws, 1, len(headers))
        _set_column_widths(ws, cols)
    wb.save(output_path)


def _normalize_role(s: str) -> str:
    """Normalize role for lookup: lowercase, strip, remove leading 'the '."""
    if not s or not isinstance(s, str):
        return ""
    s = s.strip().lower()
    if s.startswith("the "):
        s = s[4:].strip()
    return " ".join(s.split())


def load_team_mapping(wb_path: Path, config: dict) -> dict[str, str]:
    """
    Read the Team sheet and return a mapping from normalized role -> name.
    Used to resolve transcript role mentions (e.g. 'developer') to the actual person's name.
    """
    if not wb_path.exists():
        return {}
    if "team" not in config:
        return {}
    wb = load_workbook(wb_path, data_only=True)
    if "Team" not in wb.sheetnames:
        return {}
    ws = wb["Team"]
    cfg = config["team"]
    columns = cfg.get("columns", [])
    col_ids = [c["id"] for c in columns]
    name_col = col_ids.index("name") + 1 if "name" in col_ids else 1
    role_col = col_ids.index("role") + 1 if "role" in col_ids else 2
    mapping = {}
    for row in range(2, (ws.max_row or 1) + 1):
        role_val = ws.cell(row=row, column=role_col).value
        name_val = ws.cell(row=row, column=name_col).value
        if role_val and name_val:
            key = _normalize_role(str(role_val))
            if key and key not in mapping:
                mapping[key] = str(name_val).strip()
    return mapping


def resolve_owner(owner: str, team_mapping: dict[str, str]) -> str:
    """
    If owner looks like a role (matches Team sheet), return the person's name; else return owner as-is.
    """
    if not owner or not owner.strip():
        return owner or ""
    normalized = _normalize_role(owner)
    if not normalized:
        return owner.strip()
    return team_mapping.get(normalized, owner.strip())


def ensure_team_sheet_exists(wb_path: Path, config: dict) -> None:
    """If the workbook exists but has no Team sheet, add it (for workbooks created before Team was added)."""
    if not wb_path.exists() or "team" not in config:
        return
    wb = load_workbook(wb_path)
    if "Team" in wb.sheetnames:
        wb.close()
        return
    tab_cfg = config["team"]
    cols = tab_cfg.get("columns", [])
    headers = [c["header"] for c in cols]
    ws = wb.create_sheet(title="Team", index=1)
    for col_idx, header in enumerate(headers, start=1):
        ws.cell(row=1, column=col_idx, value=header)
    _apply_header_style(ws, 1, len(headers))
    _set_column_widths(ws, cols)
    wb.save(wb_path)


def get_next_row(ws) -> int:
    """Return next empty data row (after header)."""
    for row in range(2, ws.max_row + 100):
        if ws.cell(row=row, column=1).value is None and ws.cell(row=row, column=2).value is None:
            return row
    return ws.max_row + 1


def get_next_id(ws, id_col: int = 1) -> str:
    """Get next ID (R-001, A-001, etc.) based on sheet and existing IDs."""
    prefix_map = {"Risks": "R", "Actions": "A", "Issues": "I", "Decisions": "D"}
    prefix = prefix_map.get(ws.title, "X")
    max_num = 0
    for row in range(2, ws.max_row + 1):
        val = ws.cell(row=row, column=id_col).value
        if val and isinstance(val, str) and val.startswith(prefix + "-"):
            try:
                num = int(val.split("-")[1])
                max_num = max(max_num, num)
            except (IndexError, ValueError):
                pass
    return f"{prefix}-{max_num + 1:03d}"


def append_summary_row(
    wb_path: Path,
    config: dict,
    *,
    meeting_date: str = "",
    meeting_title: str = "",
    summary: str = "",
    key_discussion_points: str = "",
    decisions_made: str = "",
    open_items: str = "",
    next_steps: str = "",
    next_meeting: str = "",
) -> None:
    """Append a new row to the Summary sheet."""
    today = datetime.now().strftime("%Y-%m-%d")
    if not meeting_date:
        meeting_date = today
    wb = load_workbook(wb_path)
    ws = wb["Summary"]
    cfg = config["summary"]
    cols = [c["id"] for c in cfg["columns"]]
    row = get_next_row(ws)
    values = {
        "meeting_date": meeting_date,
        "meeting_title": meeting_title,
        "summary": summary,
        "key_discussion_points": key_discussion_points,
        "decisions_made": decisions_made,
        "open_items": open_items,
        "next_steps": next_steps,
        "next_meeting": next_meeting,
        "last_updated": today,
    }
    for col_idx, col_id in enumerate(cols, start=1):
        val = values.get(col_id, "")
        ws.cell(row=row, column=col_idx, value=val)
        ws.cell(row=row, column=col_idx).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=row, column=col_idx).border = _thin_border()
    wb.save(wb_path)


def append_risk(
    wb_path: Path,
    config: dict,
    description: str,
    *,
    category: str = "",
    impact: str = "M",
    likelihood: str = "M",
    mitigation: str = "",
    owner: str = "",
    status: str = "Open",
    due_date: str = "",
) -> None:
    """Append a risk row."""
    today = datetime.now().strftime("%Y-%m-%d")
    wb = load_workbook(wb_path)
    ws = wb["Risks"]
    cfg = config["risks"]
    cols = [c["id"] for c in cfg["columns"]]
    row = get_next_row(ws)
    rid = get_next_id(ws, 1)
    impact_val = impact.upper() if impact else "M"
    lik_val = likelihood.upper() if likelihood else "M"
    score_map = {"H": 3, "M": 2, "L": 1}
    risk_score = score_map.get(impact_val, 2) * score_map.get(lik_val, 2)
    values = {
        "id": rid,
        "description": description,
        "category": category,
        "impact": impact_val,
        "likelihood": lik_val,
        "risk_score": risk_score,
        "mitigation": mitigation,
        "owner": owner,
        "status": status,
        "due_date": due_date or "",
        "date_raised": today,
        "last_updated": today,
    }
    for col_idx, col_id in enumerate(cols, start=1):
        val = values.get(col_id, "")
        ws.cell(row=row, column=col_idx, value=val)
        ws.cell(row=row, column=col_idx).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=row, column=col_idx).border = _thin_border()
    wb.save(wb_path)


def append_action(
    wb_path: Path,
    config: dict,
    description: str,
    *,
    owner: str = "",
    due_date: str = "",
    status: str = "Not Started",
    priority: str = "Medium",
    related_to: str = "",
) -> None:
    """Append an action row."""
    today = datetime.now().strftime("%Y-%m-%d")
    wb = load_workbook(wb_path)
    ws = wb["Actions"]
    cfg = config["actions"]
    cols = [c["id"] for c in cfg["columns"]]
    row = get_next_row(ws)
    aid = get_next_id(ws, 1)
    values = {
        "id": aid,
        "description": description,
        "owner": owner,
        "due_date": due_date or "",
        "status": status,
        "priority": priority,
        "related_to": related_to,
        "date_raised": today,
        "last_updated": today,
    }
    for col_idx, col_id in enumerate(cols, start=1):
        val = values.get(col_id, "")
        ws.cell(row=row, column=col_idx, value=val)
        ws.cell(row=row, column=col_idx).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=row, column=col_idx).border = _thin_border()
    wb.save(wb_path)


def append_issue(
    wb_path: Path,
    config: dict,
    description: str,
    *,
    impact: str = "M",
    category: str = "",
    owner: str = "",
    status: str = "Raised",
    resolution: str = "",
    due_date: str = "",
    escalation: str = "",
    rag_status: str = "Amber",
) -> None:
    """Append an issue row."""
    today = datetime.now().strftime("%Y-%m-%d")
    wb = load_workbook(wb_path)
    ws = wb["Issues"]
    cfg = config["issues"]
    cols = [c["id"] for c in cfg["columns"]]
    row = get_next_row(ws)
    iid = get_next_id(ws, 1)
    values = {
        "id": iid,
        "description": description,
        "impact": (impact or "M").upper(),
        "category": category,
        "owner": owner,
        "status": status,
        "resolution": resolution,
        "due_date": due_date or "",
        "date_raised": today,
        "escalation": escalation,
        "rag_status": rag_status,
        "last_updated": today,
    }
    for col_idx, col_id in enumerate(cols, start=1):
        val = values.get(col_id, "")
        ws.cell(row=row, column=col_idx, value=val)
        ws.cell(row=row, column=col_idx).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=row, column=col_idx).border = _thin_border()
    wb.save(wb_path)


def append_decision(
    wb_path: Path,
    config: dict,
    description: str,
    *,
    rationale: str = "",
    decision_maker: str = "",
    status: str = "Accepted",
    related_items: str = "",
) -> None:
    """Append a decision row."""
    today = datetime.now().strftime("%Y-%m-%d")
    wb = load_workbook(wb_path)
    ws = wb["Decisions"]
    cfg = config["decisions"]
    cols = [c["id"] for c in cfg["columns"]]
    row = get_next_row(ws)
    did = get_next_id(ws, 1)
    values = {
        "id": did,
        "description": description,
        "rationale": rationale,
        "decision_maker": decision_maker,
        "date_made": today,
        "status": status,
        "related_items": related_items,
        "last_updated": today,
    }
    for col_idx, col_id in enumerate(cols, start=1):
        val = values.get(col_id, "")
        ws.cell(row=row, column=col_idx, value=val)
        ws.cell(row=row, column=col_idx).alignment = Alignment(wrap_text=True, vertical="top")
        ws.cell(row=row, column=col_idx).border = _thin_border()
    wb.save(wb_path)
