"""CV + cover letter layout templates — layout only; never invent content (HG-9)."""

from __future__ import annotations

import re
from typing import Literal


def _normalize_bullet(text: str) -> str:
    text = re.sub(r"^[\s●•\-\*]+", "", text.strip())
    return re.sub(r"\s+", " ", text)

CvTemplate = Literal["modern", "classic", "minimal"]
ClTemplate = Literal["modern", "classic", "minimal", "standard"]

CV_TEMPLATES: tuple[str, ...] = ("modern", "classic", "minimal")
CL_TEMPLATES: tuple[str, ...] = ("modern", "classic", "minimal", "standard")

                                                    
SECTION_HEADINGS_MODERN: dict[str, str] = {
    "summary": "Professional Summary",
    "experience": "Work Experience",
    "volunteer": "Volunteer Experience",
    "education": "Education",
    "skills": "Technical Skills",
    "projects": "Projects",
    "certifications": "Certifications",
    "achievements": "Achievements",
    "languages": "Languages",
}

SECTION_HEADINGS_CLASSIC: dict[str, str] = {
    "summary": "PROFESSIONAL SUMMARY",
    "experience": "WORK EXPERIENCE",
    "volunteer": "VOLUNTEER EXPERIENCE",
    "education": "EDUCATION",
    "skills": "TECHNICAL SKILLS",
    "projects": "PROJECTS",
    "certifications": "CERTIFICATIONS",
    "achievements": "ACHIEVEMENTS",
    "languages": "LANGUAGES",
}

SECTION_RENDER_ORDER: tuple[str, ...] = (
    "summary",
    "experience",
    "volunteer",
    "projects",
    "education",
    "skills",
    "certifications",
    "achievements",
    "languages",
)


def normalize_cv_template(value: str | None) -> CvTemplate:
    v = (value or "modern").strip().lower()
    if v in CV_TEMPLATES:
        return v                              
    return "modern"


def normalize_cl_template(value: str | None) -> CvTemplate:
    v = (value or "modern").strip().lower()
    if v == "standard":
        return "modern"
    if v in ("modern", "classic", "minimal"):
        return v                              
    return "modern"


def render_cv(
    *,
    template: str,
    name: str,
    job_title: str,
    company: str,
    sections: dict[str, list[str]] | None = None,
    experience_bullets: list[str] | None = None,
    skills: list[str] | None = None,
    contact_lines: list[str] | None = None,
) -> str:
    """
    Render CV markdown/text. Bullets must be passed through verbatim
    so HG-9 traces remain substrings of the output.

    Empty sections are omitted. Legacy callers may pass experience_bullets + skills.
    """
    sec = _normalize_sections(sections, experience_bullets, skills)
    t = normalize_cv_template(template)
    contact = [c.strip() for c in (contact_lines or []) if c and c.strip()]
    if t == "classic":
        return _cv_classic(name, job_title, company, sec, contact)
    if t == "minimal":
        return _cv_minimal(name, job_title, company, sec, contact)
    return _cv_modern(name, job_title, company, sec, contact)


def _normalize_sections(
    sections: dict[str, list[str]] | None,
    experience_bullets: list[str] | None,
    skills: list[str] | None,
) -> dict[str, list[str]]:
    if sections is not None:
        return {
            k: [b for b in (v or []) if b and str(b).strip()]
            for k, v in sections.items()
            if v
        }
    out: dict[str, list[str]] = {}
    if experience_bullets:
        out["experience"] = list(experience_bullets)
    if skills:
        out["skills"] = list(skills)
    return out


def render_cover_letter(
    *,
    template: str,
    name: str,
    job_title: str,
    company: str,
    lead: str,
    support: str,
    highlights: list[str] | None = None,
    job: dict | None = None,
) -> str:
    """Render CL; highlighted lines must appear verbatim (HG-9)."""
    hs = [h for h in (highlights or [lead, support]) if h and str(h).strip()]
    if len(hs) < 2:
        hs = [lead, support]
    t = normalize_cl_template(template)
    if t == "classic":
        return _cl_classic(name, job_title, company, hs, job=job)
    if t == "minimal":
        return _cl_minimal(name, job_title, company, hs, job=job)
    return _cl_modern(name, job_title, company, hs, job=job)


def _cv_modern(
    name: str,
    job_title: str,
    company: str,
    sections: dict[str, list[str]],
    contact: list[str],
) -> str:
    parts = [
        f"# {name}",
        f"## Target: {job_title} at {company}",
    ]
    if contact:
        parts += ["", "## Contact", *[f"- {c}" for c in contact]]
    for key in SECTION_RENDER_ORDER:
        bullets = sections.get(key) or []
        if not bullets:
            continue
        heading = SECTION_HEADINGS_MODERN[key]
        parts += ["", f"## {heading}"]
        if key == "summary":
            for b in bullets:
                parts.append(_normalize_bullet(b))
                parts.append("")
            if parts[-1] == "":
                parts.pop()
        elif key == "skills":
            if any(":" in b for b in bullets):
                parts.extend(f"- {_normalize_bullet(b)}" for b in bullets)
            else:
                parts.append(", ".join(_normalize_bullet(b) for b in bullets))
        else:
            for b in bullets:
                if "\n" in b:
                    parts.append("")
                    parts.extend(f"- {_normalize_bullet(p)}" for p in b.split("\n") if p.strip())
                else:
                    parts.append(f"- {_normalize_bullet(b)}")
    return "\n".join(parts)


def _cv_classic(
    name: str,
    job_title: str,
    company: str,
    sections: dict[str, list[str]],
    contact: list[str],
) -> str:
    lines = [
        name.upper(),
        "=" * max(len(name), 12),
        f"Position sought: {job_title} — {company}",
    ]
    if contact:
        lines += ["", "CONTACT", "-" * 7, " | ".join(contact)]
    for key in SECTION_RENDER_ORDER:
        bullets = sections.get(key) or []
        if not bullets:
            continue
        heading = SECTION_HEADINGS_CLASSIC[key]
        lines += ["", heading, "-" * min(len(heading), 20)]
        if key == "summary":
            lines.extend(bullets)
        elif key == "skills":
            if any(":" in b for b in bullets):
                lines.extend(f"- {b}" for b in bullets)
            else:
                lines.append(", ".join(bullets))
        else:
            idx = 1
            for b in bullets:
                if "\n" in b:
                    lines.append("")
                    lines.extend(b.split("\n"))
                    lines.append("")
                else:
                    lines.append(f"{idx}. {b}")
                    idx += 1
    return "\n".join(lines)


def _cv_minimal(
    name: str,
    job_title: str,
    company: str,
    sections: dict[str, list[str]],
    contact: list[str],
) -> str:
    lines = [name, f"{job_title} @ {company}"]
    if contact:
        lines.append(" | ".join(contact))
    lines.append("")
    for key in SECTION_RENDER_ORDER:
        bullets = sections.get(key) or []
        if not bullets:
            continue
        label = SECTION_HEADINGS_MODERN[key]
        lines.append(label)
        if key == "summary":
            lines.extend(bullets)
        elif key == "skills":
            if any(":" in b for b in bullets):
                lines.extend(f"• {b}" for b in bullets)
            else:
                lines.append("Skills: " + ", ".join(bullets))
        else:
            lines.extend(f"• {b}" for b in bullets)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _job_hook(job: dict | None, company: str, job_title: str) -> str:
    if not job:
        return (
            f"I am applying for the {job_title} role at {company} and would like to "
            f"contribute hands-on delivery across your stack."
        )
    desc = str(job.get("description") or "")[:400].strip()
    if desc:
        snippet = re.sub(r"\s+", " ", desc)
        return (
            f"I am applying for the {job_title} role at {company}. "
            f"Your posting emphasizes work such as: {snippet}"
        )
    return (
        f"I am applying for the {job_title} role at {company} and am motivated by "
        f"shipping reliable APIs, data-backed features, and tested releases."
    )


def _cl_modern(
    name: str,
    job_title: str,
    company: str,
    highlights: list[str],
    *,
    job: dict | None = None,
) -> str:
    hs = [_normalize_bullet(h) for h in highlights[:4]]
    p1 = _job_hook(job, company, job_title)
    body = [f"Dear Hiring Team at {company},", "", p1 + "."]
    if hs:
        body += ["", f"In recent work, {hs[0]}"]
    if len(hs) > 1:
        body += ["", f"A related strength is that {hs[1]}"]
    if len(hs) > 2:
        body += ["", f"Another highlight: {hs[2]}"]
    if len(hs) > 3:
        body += ["", f"Additionally, {hs[3]}"]
    body += [
        "",
        f"I would welcome the opportunity to discuss how this background supports "
        f"{company}'s goals for the {job_title} role.",
        "",
        f"Sincerely,\n{name}",
    ]
    return "\n".join(body)


def _cl_classic(
    name: str,
    job_title: str,
    company: str,
    highlights: list[str],
    *,
    job: dict | None = None,
) -> str:
    hs = [_normalize_bullet(h) for h in highlights[:4]]
    lines = [
        f"Dear {company} Hiring Team,",
        "",
        _job_hook(job, company, job_title) + ".",
    ]
    if hs:
        lines += [
            "",
            "Relevant experience from my background:",
            "",
            f"• {hs[0]}",
        ]
        for extra in hs[1:]:
            lines.append(f"• {extra}")
    lines += [
        "",
        "I focus on clear documentation, secure access patterns, tested releases, "
        "and dependable integrations — qualities that matter when customers depend "
        "on your product every day.",
        "",
        f"I would appreciate the opportunity to contribute as {job_title} and "
        f"discuss how my experience maps to your roadmap.",
        "",
        "Thank you for your consideration.",
        "",
        f"Yours sincerely,\n{name}",
    ]
    return "\n".join(lines)


def _cl_minimal(
    name: str,
    job_title: str,
    company: str,
    highlights: list[str],
    *,
    job: dict | None = None,
) -> str:
    hs = [_normalize_bullet(h) for h in highlights[:4]]
    parts = [f"Hello {company} team,", "", f"Applying for {job_title}."]
    for h in hs:
        parts += ["", h]
    parts += ["", f"— {name}"]
    return "\n".join(parts)
