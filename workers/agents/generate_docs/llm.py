"""Optional LLM docs draft — HG-9 grounding is still required by the graph."""

from __future__ import annotations

import json
import logging
from typing import Any

from agents.generate_docs.sections import resolve_chunk_section
from lib.llm import LlmError, chat_json, has_chat_provider

logger = logging.getLogger(__name__)

_SYSTEM = """You write a detailed, ATS-friendly tailored CV and a full cover letter using ONLY facts from the provided CV chunks.

Hard rules (HG-9 — never invent):
- Never invent employers, job titles, dates, degrees, certifications, skills, metrics, URLs, or awards.
- Every bullet_traces[].text MUST be copied or lightly trimmed from its cited chunk (keep employers, tools, dates, repo URLs).
- bullet_traces[].chunk_id must be a chunk id from the input.
- bullet_traces[].section must be one of: summary, experience, volunteer, education, skills, projects, certifications, achievements, languages.
- tailored_cv must be substantive (typically 500+ words when chunks allow): contact (email, phone, LinkedIn, GitHub, portfolio if present in chunks), Professional Summary (2–4 sentences), Work Experience with role, employer, dates and multiple bullets, Volunteer Experience, Projects with names/stack/outcomes, Education (university and high school if present), Technical Skills grouped (Languages/Frontend/Backend/…), Certifications, Achievements, spoken Languages. Omit empty sections.
- Preserve multi-line experience/project/volunteer blocks (role header + dates + bullets). Do not collapse the CV into a short numbered list.
- Prefer 8–14 experience/project bullets, grouped skill lines, and all certifications present in chunks; cap total traces at 50.
- Put certifications only under certifications; degrees/high school under education; volunteer under volunteer; awards under achievements; human languages (English/Swahili/…) under languages — never put “Languages: Python” there.
- Cover letter: 4 paragraphs (opening tied to job title/company, 2 body paragraphs with 3–4 verbatim traced highlights from experience/projects, closing). Embed at least 3 distinct traced sentences; never certification-only lines.
- Do NOT use banned fluff: results-driven, passionate about, team player, proven track record, detail-oriented, self-starter, synergy, thought leader, go-getter, outside the box.
- Single-column plain text / markdown; hyphen (-) bullets only (no ● characters).
- bullet_traces[].status should be \"accepted\".
- Return JSON only: tailored_cv, cover_letter, bullet_traces (array of {text, chunk_id, section}).
"""


def llm_generate_docs(
    *,
    chunks: list[dict[str, Any]],
    job: dict[str, Any],
    profile: dict[str, Any] | None,
    cv_template: str,
    cl_template: str,
    contact: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    if not has_chat_provider() or not chunks:
        return None

    chunk_payload = []
    for c in chunks[:60]:
        if not c.get("id") or not c.get("content"):
            continue
        chunk_payload.append(
            {
                "id": str(c.get("id")),
                "section": resolve_chunk_section(c),
                "content": str(c.get("content") or "")[:1600],
            }
        )
    if not chunk_payload:
        return None

    contact_safe: dict[str, str] = {}
    if contact:
        if contact.get("name"):
            contact_safe["name"] = str(contact["name"])[:200]
        if contact.get("email"):
            contact_safe["email"] = str(contact["email"])[:200]

    try:
        parsed = chat_json(
            purpose="docs",
            messages=[
                {"role": "system", "content": _SYSTEM},
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "job_title": str(job.get("title") or ""),
                            "company": str(job.get("company") or ""),
                            "job_description": str(job.get("description") or "")[:6000],
                            "requirements": str(job.get("requirements") or "")[:3000],
                            "cv_template": cv_template,
                            "cl_template": cl_template,
                            "headline": str(
                                (profile or {}).get("headline")
                                or (profile or {}).get("current_role")
                                or ""
                            ),
                            "contact": contact_safe,
                            "chunks": chunk_payload,
                        }
                    )[:24000],
                },
            ],
        )
    except LlmError:
        logger.warning("generate_docs_llm_unavailable")
        return None

    provider = parsed.pop("_provider", "llm")
    model = parsed.pop("_model", "unknown")
    traces = parsed.get("bullet_traces")
    if not isinstance(traces, list) or not traces:
        return None
    return {
        "tailored_cv": parsed.get("tailored_cv"),
        "cover_letter": parsed.get("cover_letter"),
        "bullet_traces": traces,
        "model_used": f"{provider}:{model}:{cv_template}",
    }
