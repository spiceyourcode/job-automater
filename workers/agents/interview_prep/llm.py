"""Optional LLM interview pack — STAR still must pass HG-9 grounding."""

from __future__ import annotations

import json
import logging
from typing import Any

from lib.cv_chunk_filters import rank_story_chunks, usable_story_sentences
from lib.llm import LlmError, chat_json, has_chat_provider

logger = logging.getLogger(__name__)


def llm_generate_prep(
    *,
    chunks: list[dict[str, Any]],
    job: dict[str, Any],
    profile: dict[str, Any] | None,
) -> dict[str, Any] | None:
    if not has_chat_provider() or not chunks:
        return None

    ranked = rank_story_chunks(chunks) or chunks[:30]
    chunk_payload = []
    for c in ranked[:20]:
        if not c.get("id"):
            continue
        cleaned = " ".join(usable_story_sentences(str(c.get("content") or "")))[:800]
        if len(cleaned) < 40:
            continue
        chunk_payload.append(
            {
                "id": str(c.get("id")),
                "section": str(c.get("section_type") or "body"),
                "content": cleaned,
            }
        )
    if not chunk_payload:
        return None

    try:
        parsed = chat_json(
            purpose="docs",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Create interview prep JSON using ONLY the CV chunks. "
                        "Never invent employers, titles, or results. "
                        "Ignore URLs, emails, and contact lines. "
                        "Q&A suggested_answer must answer the question in prose; "
                        "do not paste concatenated CV bullets. "
                        "Each STAR story must be one project: situation, task, "
                        "action, and result from the same chunk. "
                        "Negotiation talking_points must be salary-script language "
                        "using profile/job integer cents, not a random CV bullet. "
                        "Every star_stories[].chunk_ids must be real chunk ids. "
                        "STAR text must reuse words from those chunks. "
                        "Salaries are integer cents. Return JSON keys: "
                        "questions [{question,suggested_answer,category,chunk_ids}], "
                        "star_stories [{title,situation,task,action,result,chunk_ids}], "
                        "negotiation {currency,range_min_cents,range_max_cents,"
                        "target_cents,walkaway_cents,talking_points,chunk_ids}."
                    ),
                },
                {
                    "role": "user",
                    "content": json.dumps(
                        {
                            "job_title": str(job.get("title") or ""),
                            "company": str(job.get("company") or ""),
                            "salary_min": job.get("salary_min"),
                            "salary_max": job.get("salary_max"),
                            "salary_currency": job.get("salary_currency") or "KES",
                            "profile_salary_min": (profile or {}).get("salary_min"),
                            "profile_salary_max": (profile or {}).get("salary_max"),
                            "chunks": chunk_payload,
                        }
                    )[:12000],
                },
            ],
        )
    except LlmError:
        logger.warning("interview_prep_llm_unavailable")
        return None

    provider = parsed.pop("_provider", "llm")
    model = parsed.pop("_model", "unknown")
    if not isinstance(parsed.get("questions"), list):
        return None
    if not isinstance(parsed.get("star_stories"), list):
        return None
    parsed["model_used"] = f"{provider}:{model}"
    return parsed
