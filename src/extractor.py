"""
Extract Risks, Actions, Issues, and Decisions from meeting transcript text.
Uses OpenAI when API key is set; otherwise uses rule-based extraction.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
except ImportError:
    pass


@dataclass
class SummaryData:
    meeting_title: str = ""
    summary: str = ""
    key_discussion_points: str = ""
    decisions_made: str = ""
    open_items: str = ""
    next_steps: str = ""
    next_meeting: str = ""


@dataclass
class RiskItem:
    description: str
    category: str = ""
    impact: str = "M"
    likelihood: str = "M"
    mitigation: str = ""
    owner: str = ""


@dataclass
class ActionItem:
    description: str
    owner: str = ""
    due_date: str = ""
    priority: str = "Medium"
    related_to: str = ""


@dataclass
class IssueItem:
    description: str
    impact: str = "M"
    category: str = ""
    owner: str = ""
    resolution: str = ""
    escalation: str = ""


@dataclass
class DecisionItem:
    description: str
    rationale: str = ""
    decision_maker: str = ""


@dataclass
class ExtractedRAID:
    summary: SummaryData = field(default_factory=SummaryData)
    risks: list[RiskItem] = field(default_factory=list)
    actions: list[ActionItem] = field(default_factory=list)
    issues: list[IssueItem] = field(default_factory=list)
    decisions: list[DecisionItem] = field(default_factory=list)


# ---- Rule-based extraction (no API) ----

ACTION_PATTERNS = [
    r"(?:we will|we'll|we need to|need to|to do|action:?|follow ?up|follow-up)\s*[:\-]?\s*([^.\n]+)",
    r"(?:assign(?:ed)?|owner:?)\s*[:\-]?\s*([^.\n]+(?:\s+by\s+[^.\n]+)?)",
    r"(?:next step[s]?|action item[s]?)\s*[:\-]?\s*([^.\n]+)",
    r"(\b(?:send|prepare|schedule|review|confirm|update|draft|complete)\b[^.\n]{10,120})",
    r"(?:someone|team|we)\s+(?:should|must|will)\s+([^.\n]+)",
]

RISK_PATTERNS = [
    r"(?:risk[s]?|concern[s]?|worr[yied])\s*[:\-]?\s*([^.\n]+)",
    r"(?:potential\s+)?(?:risk|issue)\s+(?:is|that)\s+([^.\n]+)",
    r"(?:if\s+not\s+[^.]+\s+then\s+[^.\n]+)",
]

ISSUE_PATTERNS = [
    r"(?:issue[s]?|problem[s]?|blocker[s]?)\s*[:\-]?\s*([^.\n]+)",
    r"(?:current\s+)?(?:issue|problem)\s+(?:is|:)\s*([^.\n]+)",
    r"(?:we\s+)?(?:are\s+)?(?:facing|experiencing)\s+([^.\n]+)",
]

DECISION_PATTERNS = [
    r"(?:decide[d]?|agreed?|agreement)\s*[:\-]?\s*([^.\n]+)",
    r"(?:decision\s*[:\-]?\s*)([^.\n]+)",
    r"(?:we\s+)?(?:have\s+)?(?:decided|agreed)\s+to\s+([^.\n]+)",
    r"(?:let'?s\s+)?(?:go\s+with|choose|select)\s+([^.\n]+)",
]


def _clean(s: str) -> str:
    s = re.sub(r"\s+", " ", s).strip()
    return s[:500] if len(s) > 500 else s


def _professionalize(phrase: str) -> str:
    """
    Light professionalization for rule-based extraction: formal note style, no direct address.
    Converts conversational fragments into note-style text when AI is not used.
    """
    if not phrase or not phrase.strip():
        return phrase
    s = _clean(phrase)
    if not s:
        return phrase
    lower = s.lower()
    # Strip direct address and colloquial openings (formal note = no "you", "hey", "can you")
    for strip_start in (
        r"^hey\s+[\w\s]+,?\s*",   # "Hey Tom, " or "Hey Tom "
        r"^please\s+",
        r"^can you\s+",
        r"^could you\s+",
        r"^would you\s+",
        r"^take up to\s+",
        r"^take up\s+",
        r"^we'll\s+",
        r"^we will\s+",
        r"^we need to\s+",
        r"^need to\s+",
        r"^someone\s+",
        r"^to\s+",
        r"^i'll\s+",
        r"^i will\s+",
    ):
        s = re.sub(strip_start, "", lower, count=1, flags=re.IGNORECASE).strip()
        lower = s.lower()
    # Ensure we still have content
    s = s.strip()
    if not s:
        return phrase
    # Capitalize first letter
    s = s[0].upper() + s[1:]
    # Ensure ends with period
    s = s.rstrip()
    if s and s[-1] not in ".?!":
        s = s + "."
    # Common abbreviations
    s = re.sub(r"\beod\b", "end of day", s, flags=re.IGNORECASE)
    s = re.sub(r"\basap\b", "as soon as possible", s, flags=re.IGNORECASE)
    return s[:500] if len(s) > 500 else s


def _extract_sentences_matching(text: str, patterns: list[str], min_len: int = 15) -> list[str]:
    seen = set()
    results = []
    lower = text.lower()
    for pattern in patterns:
        for m in re.finditer(pattern, text, re.IGNORECASE):
            phrase = _clean(m.group(1) if m.lastindex else m.group(0))
            if len(phrase) >= min_len and phrase.lower() not in seen:
                seen.add(phrase.lower())
                results.append(phrase)
    return results


def _consolidate_descriptions(items: list[str], max_items: int = 6, similarity_chars: int = 50) -> list[str]:
    """
    Reduce redundant entries: drop near-duplicates (same start) and cap count.
    Keeps the first (usually most complete) of similar items.
    """
    if not items:
        return []
    seen_starts = set()
    out = []
    for s in items:
        key = s.strip().lower()[:similarity_chars] if len(s) > similarity_chars else s.strip().lower()
        if key in seen_starts:
            continue
        seen_starts.add(key)
        out.append(s)
        if len(out) >= max_items:
            break
    return out


def _first_sentence(text: str, max_len: int = 300) -> str:
    s = text.strip().split("\n")[0]
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_len:
        s = s[: max_len - 3] + "..."
    return s


def _summarize_professionally(text: str, max_len: int = 300) -> str:
    """First meaningful sentence(s) of transcript, rewritten in formal style for summary/discussion."""
    raw = _first_sentence(text, max_len)
    if not raw:
        return ""
    # Capitalize and ensure period
    s = raw.strip()
    if s:
        s = s[0].upper() + s[1:].rstrip()
        if s and s[-1] not in ".?!":
            s = s + "."
    return s


def extract_rule_based(transcript: str) -> ExtractedRAID:
    """
    Extract RAID items using keyword/sentence patterns; consolidate and professionalize.
    Limits and deduplicates entries so the log is not flooded with fragment rows.
    """
    out = ExtractedRAID()
    out.summary.summary = _summarize_professionally(transcript, 280)
    out.summary.key_discussion_points = _summarize_professionally(transcript, 400)
    raw_actions = _extract_sentences_matching(transcript, ACTION_PATTERNS)
    raw_risks = _extract_sentences_matching(transcript, RISK_PATTERNS, min_len=20)
    raw_issues = _extract_sentences_matching(transcript, ISSUE_PATTERNS, min_len=20)
    raw_decisions = _extract_sentences_matching(transcript, DECISION_PATTERNS, min_len=15)
    for phrase in _consolidate_descriptions(raw_actions, max_items=6):
        out.actions.append(ActionItem(description=_professionalize(phrase)))
    for phrase in _consolidate_descriptions(raw_risks, max_items=3):
        out.risks.append(RiskItem(description=_professionalize(phrase)))
    for phrase in _consolidate_descriptions(raw_issues, max_items=3):
        out.issues.append(IssueItem(description=_professionalize(phrase)))
    for phrase in _consolidate_descriptions(raw_decisions, max_items=4):
        out.decisions.append(DecisionItem(description=_professionalize(phrase)))
    return out


# ---- OpenAI-based extraction ----

SYSTEM_PROMPT = """You are a project management expert. Your task is to INTERPRET the meeting, CONSOLIDATE content, and produce a minimal RAID log in professional/technical language. Do NOT paste or mirror the transcript.

STEP 1 – UNDERSTAND CONTEXT
- Read the whole conversation. Identify distinct themes: what was actually agreed, what is one action vs several mentions of the same action, what is one risk vs one issue.
- Same item in different words = ONE entry. Example: "Sarah will fix the login" and "login fix by next Friday" and "we're on the mobile login issue" → one Issue or Action: "Mobile login timeout to be resolved; target completion next Friday." Owner: Sarah.
- Do not create an entry for every speaker turn or every sentence. Create only as many entries as there are genuinely distinct risks, actions, issues, and decisions.

STEP 2 – REFRAME IN PROFESSIONAL/TECHNICAL LANGUAGE
- Use business and project management terminology: requirements sign-off, deliverables, stakeholder, mitigation, contingency, scope, dependency, escalation, etc.
- Write as brief, formal notes. Passive voice or neutral imperative. No dialogue, no "we said", no "can you", no "hey". Assignees only in owner/decision_maker fields.
- Do not copy phrases from the transcript. Rewrite so it reads like official project documentation.

STEP 3 – DECIDE HOW MANY ENTRIES
- Summary: ONE coherent summary (2–4 sentences). Key discussion points: a few consolidated themes, not a line-by-line list.
- Risks: Only real risks (threats), one per distinct risk. Often 0–3 per meeting.
- Actions: One per distinct task. Merge "send the plan" and "I'll send the project plan by EOD" into one action. Often 2–6 per meeting.
- Issues: One per distinct current problem. Often 0–2 per meeting.
- Decisions: One per distinct agreement. Same decision stated twice = one entry. Often 1–4 per meeting.
- When in doubt, fewer entries. Prefer consolidating into one clear entry over multiple fragment entries.

OUTPUT RULES
- Empty or near-duplicate entries: omit them. Return only entries that add value.
- description/owner: use professional wording; owner only in the owner field.
- impact/likelihood: H, M, or L only.

Return ONLY valid JSON with this structure (no markdown, no code block). Omit any risk/action/issue/decision that is not a distinct, substantive item:
{
  "summary": {
    "meeting_title": "",
    "summary": "",
    "key_discussion_points": "",
    "decisions_made": "",
    "open_items": "",
    "next_steps": "",
    "next_meeting": ""
  },
  "risks": [{"description": "", "category": "", "impact": "M", "likelihood": "M", "mitigation": "", "owner": ""}],
  "actions": [{"description": "", "owner": "", "due_date": "", "priority": "Medium", "related_to": ""}],
  "issues": [{"description": "", "impact": "M", "category": "", "owner": "", "resolution": "", "escalation": ""}],
  "decisions": [{"description": "", "rationale": "", "decision_maker": ""}]
}
"""


def extract_with_openai(transcript: str) -> ExtractedRAID:
    """Extract RAID using OpenAI API (requires OPENAI_API_KEY in env)."""
    try:
        from openai import OpenAI
    except ImportError:
        raise ImportError("openai package required. Install with: pip install openai")
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise ValueError("OPENAI_API_KEY not set. Use .env or export. Falling back to rule-based extraction.")
    client = OpenAI(api_key=api_key)
    # Truncate if very long to stay within context
    text = transcript[:28000] if len(transcript) > 28000 else transcript
    resp = client.chat.completions.create(
        model=os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Meeting transcript:\n\n{text}"},
        ],
        temperature=0.2,
    )
    raw = resp.choices[0].message.content
    # Strip possible markdown code block
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```\s*$", "", raw)
    data = json.loads(raw)
    return _parsed_to_raid(data)


def _norm_impact(s: str) -> str:
    if not s:
        return "M"
    s = str(s).strip().upper()
    if s in ("H", "HIGH"):
        return "H"
    if s in ("L", "LOW"):
        return "L"
    return "M"


def _is_substantive(s: str, min_len: int = 12) -> bool:
    """Exclude empty or trivial text that would create noise in the RAID log."""
    if not s or not isinstance(s, str):
        return False
    t = s.strip()
    return len(t) >= min_len and t.lower() not in ("n/a", "na", "none", "tbd", "-", "—")


def _parsed_to_raid(data: dict) -> ExtractedRAID:
    out = ExtractedRAID()
    s = data.get("summary") or {}
    out.summary = SummaryData(
        meeting_title=(s.get("meeting_title") or "").strip(),
        summary=(s.get("summary") or "").strip(),
        key_discussion_points=(s.get("key_discussion_points") or "").strip(),
        decisions_made=(s.get("decisions_made") or "").strip(),
        open_items=(s.get("open_items") or "").strip(),
        next_steps=(s.get("next_steps") or "").strip(),
        next_meeting=(s.get("next_meeting") or "").strip(),
    )
    for r in data.get("risks") or []:
        desc = (r.get("description") or "").strip()
        if _is_substantive(desc):
            out.risks.append(RiskItem(
                description=desc,
                category=(r.get("category") or "").strip(),
                impact=_norm_impact(r.get("impact")),
                likelihood=_norm_impact(r.get("likelihood")),
                mitigation=(r.get("mitigation") or "").strip(),
                owner=(r.get("owner") or "").strip(),
            ))
    for a in data.get("actions") or []:
        desc = (a.get("description") or "").strip()
        if _is_substantive(desc):
            out.actions.append(ActionItem(
                description=desc,
                owner=(a.get("owner") or "").strip(),
                due_date=(a.get("due_date") or "").strip(),
                priority=(a.get("priority") or "Medium").strip(),
                related_to=(a.get("related_to") or "").strip(),
            ))
    for i in data.get("issues") or []:
        desc = (i.get("description") or "").strip()
        if _is_substantive(desc):
            out.issues.append(IssueItem(
                description=desc,
                impact=_norm_impact(i.get("impact")),
                category=(i.get("category") or "").strip(),
                owner=(i.get("owner") or "").strip(),
                resolution=(i.get("resolution") or "").strip(),
                escalation=(i.get("escalation") or "").strip(),
            ))
    for d in data.get("decisions") or []:
        desc = (d.get("description") or "").strip()
        if _is_substantive(desc):
            out.decisions.append(DecisionItem(
                description=desc,
                rationale=(d.get("rationale") or "").strip(),
                decision_maker=(d.get("decision_maker") or "").strip(),
            ))
    return out


def extract(transcript: str, use_ai: bool = True) -> ExtractedRAID:
    """
    Extract RAID from transcript. Uses OpenAI if OPENAI_API_KEY is set and use_ai=True;
    otherwise uses rule-based extraction.
    """
    if use_ai and os.environ.get("OPENAI_API_KEY"):
        try:
            return extract_with_openai(transcript)
        except Exception:
            return extract_rule_based(transcript)
    return extract_rule_based(transcript)
