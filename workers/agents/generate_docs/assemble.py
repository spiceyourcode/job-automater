"""Structured CV sections from cv_chunks — HG-9, auto-accepted traces (P9.5)."""

from __future__ import annotations

import re
from typing import Any

from agents.generate_docs.sections import resolve_chunk_section
from lib.cv_chunk_filters import (
    chunk_action_verbs,
    chunk_contact_noise_ratio,
    clean_cv_header,
    cv_bullet_clauses,
)

SECTION_CAPS: dict[str, int] = {
    "summary": 3,
    "experience": 8,
    "projects": 6,
    "certifications": 6,
    "skills": 15,
    "education": 4,
    "languages": 2,
}

_MAX_TRACES = 25

_CERT_RE = re.compile(
    r"fundamentals of|certification|certificate|cohort|course\s+\-|"
    r"great learning|cisco|microsoft|cybertalents",
    re.I,
)
_SKILL_HEADER_RE = re.compile(
    r"^(backend|frontend|languages|api\s*&|databases|devops|quality)\b",
    re.I,
)


def format_preferred_location(entry: Any) -> str:
    if isinstance(entry, str):
        return entry.strip()
    if isinstance(entry, dict):
        city = str(entry.get("city") or "").strip()
        country = str(entry.get("country") or entry.get("state") or "").strip()
        remote = entry.get("remote_ok") or entry.get("remoteOk")
        parts = [p for p in (city, country) if p]
        label = ", ".join(parts) if parts else ""
        if remote and label:
            return f"{label} (remote OK)"
        if label:
            return label
        if remote:
            return "Remote"
    return ""


def format_contact_lines(
    profile: dict[str, Any] | None,
    contact: dict[str, Any] | None,
) -> list[str]:
    lines: list[str] = []
    if contact:
        email = str(contact.get("email") or "").strip()
        if email and "@" in email:
            lines.append(email)
        phone = str(contact.get("phone") or "").strip()
        if phone and re.search(r"\d{9,}", phone):
            lines.append(phone)
    if profile:
        locs = profile.get("preferred_locations")
        if isinstance(locs, list):
            for item in locs[:2]:
                loc = format_preferred_location(item)
                if loc and loc not in lines:
                    lines.append(loc)
        elif locs:
            loc = format_preferred_location(locs)
            if loc:
                lines.append(loc)
        linkedin = str(profile.get("linkedin_url") or profile.get("linkedin") or "").strip()
        if linkedin.startswith("http"):
            lines.append(linkedin)
    return lines


def _job_blob(job: dict[str, Any]) -> str:
    return " ".join(
        str(job.get(k) or "")
        for k in ("title", "company", "description", "requirements", "responsibilities")
    ).lower()


def _score_clause(text: str, job_blob: str) -> float:
    tokens = [w for w in re.findall(r"[a-z0-9+#.-]{4,}", text.lower()) if len(w) > 3]
    if not tokens:
        return 0.0
    hits = sum(1 for w in tokens if w in job_blob)
    bonus = 0.5 if chunk_action_verbs(text) else 0.0
    return hits / len(tokens) + bonus


def _normalize_line(text: str) -> str:
    text = re.sub(r"^[\s●•\-\*]+", "", text.strip())
    text = re.sub(r"\s+", " ", text)
    return text


def _is_noise_line(text: str) -> bool:
    if len(text) < 12:
        return True
    if re.search(r"[\w.-]+@[\w.-]+\.\w+", text):
        return True
    if re.search(r"^[A-Z][a-z]+\s+[A-Z][a-z]+$", text):
        return True
    if re.search(r"^--\s*\d+\s+of\s+\d+", text):
        return True
    if _SKILL_HEADER_RE.match(text) and len(text) < 80:
        return True
    return False


def _is_cert_line(text: str) -> bool:
    return bool(_CERT_RE.search(text))


def _qualifies_education(text: str) -> bool:
    return bool(
        re.search(
            r"\b(university|college|bachelor|b\.?s\.?|master|m\.?s\.?|"
            r"phd|degree|diploma|gpa|chuka)\b",
            text,
            re.I,
        )
    )


def _mislabeled_as_education(text: str) -> bool:
    """Course/project lines that must not land under Education."""
    return bool(
        re.search(
            r"\b(learnathon|student performance|jest|jwt|zod|scikit|"
            r"xgboost|catboost|pandas|mediamap)\b",
            text,
            re.I,
        )
    )


def _is_language_line(text: str) -> bool:
    return bool(
        re.search(
            r"\b(english|swahili|spanish|french|german|arabic)\b",
            text,
            re.I,
        )
    ) and bool(
        re.search(
            r"\b(professional|fluent|native|conversational|bilingual)\b",
            text,
            re.I,
        )
    )


def _should_preserve_block(content: str, section: str) -> bool:
    if section not in ("experience", "projects"):
        return False
    lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
    if len(lines) < 2:
        return False
    if not chunk_action_verbs(content):
        return False
    bulletish = sum(
        1 for ln in lines if re.match(r"^[\s●•\-\*]", ln) or ln.startswith("-")
    )
    has_url = "github.com" in content.lower() or "repo:" in content.lower()
    return bulletish >= 1 or len(lines) >= 3 or has_url


def _format_preserved_block(content: str) -> str:
    out: list[str] = []
    for raw in content.splitlines():
        ln = raw.strip()
        if not ln or _is_noise_line(ln):
            continue
        if re.match(r"^[\s●•\-\*]", ln) or ln.startswith("-"):
            out.append(_normalize_line(ln))
        else:
            out.append(re.sub(r"\s+", " ", ln))
    return "\n".join(out)


def _clause_section_hint(text: str, default: str) -> str:
    if _is_cert_line(text):
        return "certifications"
    if re.search(r"\b(university|college|bachelor|master|gpa|degree)\b", text, re.I):
        return "education"
    if re.search(
        r"\b(repo:|github\.com/|built|designed|implemented|developed|engineered)\b",
        text,
        re.I,
    ):
        if re.search(r"\b(project|platform|api)\b", text, re.I) or "repo:" in text.lower():
            return "projects"
        return "experience"
    return default


def _collect_clauses(
    chunk: dict[str, Any],
    job_blob: str,
) -> list[tuple[str, str, str, float]]:
    """Return (text, chunk_id, section, score) candidates."""
    cid = str(chunk["id"])
    content = clean_cv_header(str(chunk.get("content") or ""))
    if len(content) < 40:
        return []
    if chunk_contact_noise_ratio(content) > 0.55 and not chunk_action_verbs(content):
        if not _is_cert_line(content):
            return []

    base_section = resolve_chunk_section(chunk)
    if base_section == "body":
        if chunk_action_verbs(content):
            base_section = "experience"
        elif _is_cert_line(content):
            base_section = "certifications"
        else:
            return []

    if _should_preserve_block(content, base_section):
        block = _format_preserved_block(content)
        if len(block) >= 40:
            score = _score_clause(block, job_blob)
            return [(block, cid, base_section, score + 0.25)]

    out: list[tuple[str, str, str, float]] = []
    for raw in cv_bullet_clauses(content):
        line = _normalize_line(raw)
        if _is_noise_line(line):
            continue
        section = _clause_section_hint(line, base_section)
        if section == "experience" and _is_cert_line(line):
            section = "certifications"
        if section == "education":
            if _mislabeled_as_education(line) or not _qualifies_education(line):
                section = base_section if base_section != "education" else "experience"
        if section == "languages" and not _is_language_line(line):
            continue
        score = _score_clause(line, job_blob)
        out.append((line, cid, section, score))
    return out


def assemble_sections(
    *,
    chunks: list[dict[str, Any]],
    job: dict[str, Any],
    accepted_traces: list[dict[str, Any]] | None = None,
    regenerate_sections: list[str] | None = None,
) -> tuple[dict[str, list[str]], list[dict[str, str]], list[str]]:
    """
    Build section bullets, traces (status=accepted), and cover-letter line picks.
    """
    job_blob = _job_blob(job)
    regen = {s.strip().lower() for s in (regenerate_sections or []) if s}
    sections: dict[str, list[str]] = {k: [] for k in SECTION_CAPS}
    traces: list[dict[str, str]] = []
    seen: set[str] = set()

    def want_section(section: str) -> bool:
        if not regen:
            return True
        return section.lower() in regen

    def can_add(section: str) -> bool:
        return len(sections.get(section, [])) < SECTION_CAPS.get(section, 8)

    def add_line(text: str, cid: str, section: str) -> bool:
        if not want_section(section):
            return False
        if section == "education" and not _qualifies_education(text):
            return False
        if section == "languages" and not _is_language_line(text):
            return False
        if not can_add(section):
            return False
        key = text.lower()
        if key in seen:
            return False
        seen.add(key)
        sections[section].append(text)
        if len(traces) < _MAX_TRACES:
            traces.append(
                {
                    "text": text,
                    "chunk_id": cid,
                    "section": section,
                    "status": "accepted",
                }
            )
        return True

    for raw in accepted_traces or []:
        text = _normalize_line(str(raw.get("text") or ""))
        cid = str(raw.get("chunk_id") or raw.get("chunkId") or "").strip()
        section = str(raw.get("section") or "experience").strip().lower()
        if section == "body":
            section = "experience"
        if len(text) < 8 or not cid:
            continue
        add_line(text, cid, section)

    candidates: list[tuple[str, str, str, float]] = []
    for ch in chunks:
        candidates.extend(_collect_clauses(ch, job_blob))

    candidates.sort(key=lambda x: -x[3])
    for text, cid, section, _score in candidates:
        # Renderers split multiline blocks into separate bullets with prefixes.
        # Add one trace per line so HG-9 substring checks still match output.
        pieces = [p.strip() for p in text.split("\n") if p.strip()] or [text]
        for piece in pieces:
            add_line(piece, cid, section)

    if want_section("summary") and not sections["summary"]:
        for text, cid, section, _score in candidates:
            if section not in ("experience", "projects"):
                continue
            if _is_cert_line(text) or not chunk_action_verbs(text):
                continue
            if "\n" in text:
                continue
            if add_line(text, cid, "summary"):
                if len(sections["summary"]) >= SECTION_CAPS["summary"]:
                    break

    if want_section("skills") and not sections["skills"]:
        for ch in chunks:
            st = str(ch.get("section_type") or "").lower()
            if resolve_chunk_section(ch) != "skills" and st != "skills":
                continue
            body = str(ch.get("content") or "")
            cid = str(ch["id"])
            if re.search(r"[,|/]", body):
                for token in re.split(r"[,|\n/]+", body):
                    token = re.sub(
                        r"^(skills|technical skills|core stack)\s*:?\s*",
                        "",
                        token.strip(),
                        flags=re.I,
                    )
                    token = token.strip()
                    if len(token) < 2 or len(token) > 60:
                        continue
                    if _is_cert_line(token):
                        continue
                    add_line(token, cid, "skills")
            for token in re.findall(
                r"\b(python|typescript|javascript|node\.?js|nestjs|fastapi|django|"
                r"react|postgresql|mysql|docker|kubernetes|aws|azure|git|rest|graphql|"
                r"playwright|redis|sqlalchemy)\b",
                body,
                re.I,
            ):
                add_line(token.lower(), cid, "skills")

    filled = {k: v for k, v in sections.items() if v}
    cover_lines = pick_cover_letter_lines(filled, job, chunks=chunks)
    if len(cover_lines) < 2 and traces:
        seen_cl: set[str] = set()
        for tr in traces:
            t = tr["text"]
            key = t.lower()
            if key in seen_cl:
                continue
            seen_cl.add(key)
            cover_lines.append(t)
            if len(cover_lines) >= 2:
                break
    if len(cover_lines) == 1:
        cover_lines.append(cover_lines[0])
    return filled, traces, cover_lines


def pick_cover_letter_lines(
    sections: dict[str, list[str]],
    job: dict[str, Any],
    *,
    chunks: list[dict[str, Any]] | None = None,
) -> list[str]:
    job_blob = _job_blob(job)
    pool: list[tuple[float, str, str]] = []
    for sec in ("experience", "projects", "summary"):
        for line in sections.get(sec) or []:
            if _is_cert_line(line) or _is_noise_line(line):
                continue
            if "\n" in line:
                for piece in line.split("\n"):
                    piece = piece.strip()
                    if _is_cert_line(piece) or len(piece) < 24:
                        continue
                    if not chunk_action_verbs(piece) and sec != "summary":
                        continue
                    pool.append((_score_clause(piece, job_blob), piece, sec))
                continue
            if not chunk_action_verbs(line) and sec != "summary":
                continue
            pool.append((_score_clause(line, job_blob), line, sec))
    pool.sort(key=lambda x: -x[0])
    picked: list[str] = []
    used: set[str] = set()
    for _score, ln, _sec in pool:
        key = ln.lower()
        if key in used:
            continue
        used.add(key)
        picked.append(ln)
        if len(picked) >= 4:
            break
    if len(picked) < 3 and chunks:
        for ch in chunks:
            content = str(ch.get("content") or "")
            if len(content) < 80 or not chunk_action_verbs(content):
                continue
            for piece in cv_bullet_clauses(content)[:6]:
                piece = _normalize_line(piece)
                if _is_cert_line(piece) or len(piece) < 24:
                    continue
                key = piece.lower()
                if key in used:
                    continue
                used.add(key)
                picked.append(piece)
                if len(picked) >= 4:
                    break
            if len(picked) >= 4:
                break
    if not picked:
        for sec in sections:
            for line in sections[sec]:
                if not _is_cert_line(line) and line.lower() not in used:
                    picked.append(line)
                    break
            if picked:
                break
    return picked
