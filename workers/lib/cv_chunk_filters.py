"""Shared CV chunk text helpers for HG-9 grounded doc agents."""

from __future__ import annotations

import re
from typing import Any

_STORY_SECTION_PRIORITY = (
    "experience",
    "work",
    "projects",
    "body",
)
_SKIP_STORY_SECTIONS = frozenset(
    {"certifications", "education", "skills", "languages", "summary", "contact"}
)


_BULLET_LEAD = re.compile(r"^[\s●•\-\*]+")
_URL_RE = re.compile(r"https?://|www\.", re.I)
_EMAIL_RE = re.compile(r"[\w.-]+@[\w.-]+\.\w+")
_SOCIAL_HOST_RE = re.compile(
    r"linkedin\.com|github\.com/in/|twitter\.com|x\.com/",
    re.I,
)
_NAME_ONLY_RE = re.compile(r"^[A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?$")
_PAGE_MARK_RE = re.compile(r"--\s*\d+\s+of\s+\d+\s*--", re.I)
_CERT_LINE_RE = re.compile(r"fundamentals of .+ - ", re.I)


def _normalize_clause(line: str) -> str:
    line = _BULLET_LEAD.sub("", line.strip())
    line = re.sub(r"\s+", " ", line)
    if line and not re.search(r"[.!?]$", line):
        line = line.rstrip(",;") + "."
    return line


def cv_bullet_clauses(text: str) -> list[str]:
    """One entry per CV bullet or sentence (stripped, period-terminated)."""
    raw_lines = re.split(r"[\n\r]+", text)
    clauses: list[str] = []
    for raw in raw_lines:
        raw = raw.strip()
        if not raw:
            continue
        if _BULLET_LEAD.match(raw) or raw.startswith("-"):
            clause = _normalize_clause(raw)
            if len(clause) >= 16:
                clauses.append(clause)
            continue
        for piece in re.split(r"(?<=[.!?])\s+", raw):
            clause = _normalize_clause(piece)
            if len(clause) >= 16:
                clauses.append(clause)
    return clauses


def cv_sentences(text: str) -> list[str]:
    clauses = cv_bullet_clauses(text)
    if clauses:
        return clauses
    return [text.strip()] if text.strip() else []


def is_contact_or_url_line(line: str) -> bool:
    s = line.strip().lstrip("-•*")
    if not s:
        return True
    if _URL_RE.search(s) or _SOCIAL_HOST_RE.search(s) or _EMAIL_RE.search(s):
        return True
    if _NAME_ONLY_RE.fullmatch(s):
        return True
    if _PAGE_MARK_RE.search(s):
        return True
    if _CERT_LINE_RE.search(s):
        return True
    if re.search(r"[\+\d\s().-]{10,}", s) and not re.search(r"\d{4}", s):
        return True
    bare = re.sub(r"[^\w\s]", "", s).strip().lower()
    if bare in {"linkedin", "github", "portfolio", "twitter", "website"}:
        return True
    return False


def usable_story_sentences(text: str) -> list[str]:
    """Sentences suitable for STAR/Q&A: no URLs, contact, or duplicates."""
    seen: set[str] = set()
    out: list[str] = []
    for sent in cv_sentences(text):
        if is_contact_or_url_line(sent):
            continue
        key = re.sub(r"\s+", " ", sent.lower()).strip(" .;")
        if len(key) < 16:
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append(sent)
    return out


def chunk_action_verbs(text: str) -> bool:
    return bool(
        re.search(
            r"\b(built|build|designed|design|implemented|implement|developed|develop|"
            r"engineered|led|created|create|architected|automated|migrated|deployed|"
            r"integrated|reduced|increased|maintain|maintained|train|trained|"
            r"delivered|collaborate|collaborated|worked|work)\b",
            text,
            re.I,
        )
    )


def chunk_contact_noise_ratio(content: str) -> float:
    units = [ln.strip() for ln in content.split("\n") if ln.strip()]
    if len(units) <= 1:
        units = cv_sentences(content) or units
    if not units:
        return 1.0
    noisy = sum(1 for unit in units if is_contact_or_url_line(unit))
    return noisy / len(units)


def clean_cv_header(text: str) -> str:
    lines = text.split("\n")
    cleaned: list[str] = []
    found_content = False
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if is_contact_or_url_line(line):
            continue
        if ":" in line and len(line.split(":", 1)[-1].strip()) >= 6:
            cleaned.append(line)
            found_content = True
            continue
        if re.match(
            r"^(professional summary|work experience|volunteer( experience)?|"
            r"technical skills|education|projects?|certifications?|"
            r"achievements?|languages|skills)$",
            line,
            re.I,
        ):
            cleaned.append(line)
            found_content = True
            continue
        if re.search(
            r"\b(english|swahili|kiswahili|spanish|french|german|arabic)\b",
            line,
            re.I,
        ) and not re.search(
            r"\b(python|javascript|typescript|golang|java\b|php|html)\b",
            line,
            re.I,
        ):
            cleaned.append(line)
            found_content = True
            continue
        if not found_content and re.search(
            r"[@+]\d|linkedin|github|nakuru|kenya|summary|skills|backend|languages|"
            r"api|integration|databases|devops|quality",
            line,
            re.I,
        ):
            if not re.search(
                r"\b(built|designed|implemented|developed|engineered|optimized|reduced|"
                r"increased|achieved|delivered|managed|led|created|architected|automated|"
                r"refactored|migrated|deployed|configured|integrated|debugged|troubleshot|"
                r"solved|fixed|maintained|monitored|established|defined|documented|"
                r"trained|volunteer)\b",
                line,
                re.I,
            ):
                continue
        if not found_content and re.search(r"^[A-Z][a-z]+\s+[A-Z][a-z]+$", line):
            continue
        if is_contact_or_url_line(line):
            continue
        if len(line) > 80 or found_content:
            found_content = True
            cleaned.append(line)
        elif len(line) > 50:
            found_content = True
            cleaned.append(line)
    return "\n".join(cleaned) if cleaned else text


def is_story_chunk(c: dict[str, Any]) -> bool:
    section = str(c.get("section_type") or "").lower()
    content = str(c.get("content") or "").strip()
    if not content or not c.get("id") or len(content) < 80:
        return False
    if section in _SKIP_STORY_SECTIONS:
        return False
    usable = usable_story_sentences(content)
    if not usable:
        return False
    usable_blob = " ".join(usable)
    if len(usable_blob) < 40:
        return False
    if chunk_contact_noise_ratio(content) > 0.7 and not chunk_action_verbs(usable_blob):
        return False
    if section in {"experience", "work", "projects"}:
        return bool(chunk_action_verbs(usable_blob) or len(usable) >= 2)
    if section in {"body", "volunteer", ""}:
        return chunk_action_verbs(usable_blob)
    return False


def rank_story_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    ranked: list[tuple[tuple[int, int, int, int], dict[str, Any]]] = []
    for c in chunks:
        if not is_story_chunk(c):
            continue
        content = str(c.get("content") or "")
        usable = usable_story_sentences(content)
        section = str(c.get("section_type") or "body").lower()
        try:
            prio = _STORY_SECTION_PRIORITY.index(section)
        except ValueError:
            prio = len(_STORY_SECTION_PRIORITY)
        noise_pen = int(chunk_contact_noise_ratio(content) * 20)
        verb_bonus = -3 if chunk_action_verbs(" ".join(usable)) else 0
        ranked.append(((prio, noise_pen, verb_bonus, -len(usable)), c))
    ranked.sort(key=lambda x: x[0])
    return [c for _, c in ranked[:8]]
