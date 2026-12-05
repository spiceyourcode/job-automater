"""Heuristic interview pack from job + cv_chunks only (HG-9).
Smart STAR extraction with guaranteed grounding."""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urlparse

from lib.cv_chunk_filters import (
    chunk_action_verbs,
    clean_cv_header,
    rank_story_chunks,
    usable_story_sentences,
)

_REQ_STOPWORDS = frozenset(
    {
        "tasks",
        "task",
        "hiring",
        "engineers",
        "backend",
        "frontend",
        "we're",
        "were",
        "coding",
        "engineer",
        "software",
        "developer",
        "designer",
        "senior",
        "junior",
        "remote",
        "hybrid",
        "full",
        "stack",
        "time",
        "role",
        "position",
        "looking",
        "join",
        "team",
        "work",
        "working",
        "about",
        "your",
        "our",
        "this",
        "that",
        "with",
        "from",
        "have",
        "will",
        "would",
        "could",
        "should",
        "must",
        "need",
        "using",
        "based",
        "years",
        "experience",
        "experienced",
        "codebase",
        "know",
        "well",
        "highly",
        "strong",
        "familiar",
        "comfortable",
        "understand",
        "understanding",
        "including",
        "ability",
        "preferred",
        "ideally",
        "someone",
        "looking",
        "opportunity",
        "actions",
        "deployment",
    }
)

_STAR_FIELD_CAP = 420
_TECH_HINT = re.compile(
    r"\b(python|javascript|typescript|java|golang|rust|ruby|php|sql|"
    r"postgresql|postgres|mysql|mongodb|redis|fastapi|django|flask|react|"
    r"nextjs|node|docker|kubernetes|aws|azure|gcp|graphql|rest|api|"
    r"github|gitlab|langchain|openai|tensorflow|pytorch)\b",
    re.I,
)


def _story_title(c: dict[str, Any], sentences: list[str] | None = None) -> str:
    for line in sentences or usable_story_sentences(str(c.get("content") or "")):
        line = line.strip().lstrip("-•*")
        if len(line) < 12:
            continue
        return line[:200]
    section = str(c.get("section_type") or "experience").replace("_", " ").strip()
    if section.lower() == "body":
        section = "experience"
    return f"{section.title()} highlight"


def _overlap_tokens(text: str, haystack: str) -> bool:
    """Check if text has >=35% token overlap with haystack."""
    tokens = [w for w in text.lower().split() if len(w) > 3]
    if not tokens:
        return False
    h = haystack.lower()
    hits = sum(1 for w in tokens if w in h)
    return hits / len(tokens) >= 0.35


def _trim_star_field(text: str) -> str:
    text = re.sub(r"\s*●\s*", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= _STAR_FIELD_CAP:
        return text
    cut = text[:_STAR_FIELD_CAP]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(",;.") + "."


def _ensure_grounded(field_text: str, chunk_content: str) -> str:
    """Keep field inside cited chunk words (HG-9) without pasting extra bullets."""
    if not field_text or not chunk_content:
        return _trim_star_field(field_text)
    field_text = _trim_star_field(field_text)
    if _overlap_tokens(field_text, chunk_content):
        return field_text
    usable = usable_story_sentences(chunk_content)
    field_l = field_text.lower()
    for sent in usable:
        if sent.lower() == field_l:
            return field_text
        if _overlap_tokens(field_text, sent):
            return _trim_star_field(sent)
    return field_text if usable else field_text


def _classify_sentence(sentence: str) -> str:
    """Classify sentence as situation/task/action/result based on keywords."""
    s = sentence.lower()
                                         
    if re.search(
        r"\b(improved|reduced|increased|optimized|optimised|achieved|delivered|"
        r"saved|cut|boosted|grew|lowered|decreased|~?\d+%|approximately \d+%|\d+x|x \d+)\b",
        s,
    ):
        return "result"
                                    
    if re.search(r"\b(built|designed|implemented|developed|created|engineered|architected|automated|refactored|migrated|deployed|configured|integrated|optimized|debugged|troubleshot|solved|fixed|maintained|monitored|established|defined|documented)\b", s):
        return "action"
                                               
    if re.search(r"\b(responsible for|tasked with|challenge|goal|objective|required to|needed to|had to|must|ensure|manage|lead|oversee|coordinate|collaborate)\b", s):
        return "task"
                                                         
    if re.search(r"\b(as a|in my role|at |working|joined|position|company|team|project|platform|system|service|application)\b", s):
        return "situation"
    return "situation"


_SIG_STOP = _REQ_STOPWORDS | {
    "using",
    "used",
    "through",
    "technical",
    "practical",
    "learners",
    "materials",
}


def _sig_tokens(text: str) -> set[str]:
    return {
        w
        for w in re.findall(r"[a-z][a-z0-9+#.]{3,}", text.lower())
        if w not in _SIG_STOP
    }


def _pick_story_cluster(sentences: list[str], job: dict[str, Any] | None) -> list[str]:
    """Keep sentences that belong to one experience, not a CV mash-up."""
    if not sentences:
        return []
    job_blob = " ".join(
        str((job or {}).get(k) or "")
        for k in ("title", "description", "requirements", "company")
    )
    job_toks = _sig_tokens(job_blob)

    def score(sent: str) -> tuple[int, int, int]:
        toks = _sig_tokens(sent)
        return (
            len(toks & job_toks),
            1 if chunk_action_verbs(sent) else 0,
            min(len(sent), 280),
        )

    seed = max(sentences, key=score)
    seed_toks = _sig_tokens(seed)
    cluster: list[str] = []
    for sent in sentences:
        toks = _sig_tokens(sent)
        if sent == seed or (seed_toks and len(toks & seed_toks) >= 2):
            cluster.append(sent)
    if seed not in cluster:
        cluster.insert(0, seed)
    if len(cluster) > 4:
        rest = [s for s in cluster if s != seed][:3]
        cluster = [seed] + rest
        cluster.sort(key=lambda s: sentences.index(s))
    return cluster


def _parse_star_from_chunk(
    c: dict[str, Any], job: dict[str, Any] | None = None
) -> dict[str, str] | None:
    """Parse one CV experience into STAR from the same story cluster."""
    content = clean_cv_header(str(c.get("content") or "").strip())
    sentences = usable_story_sentences(content)
    if not sentences:
        return None
    blob = " ".join(sentences)
    if len(blob) < 40:
        return None
    if not chunk_action_verbs(blob) and len(sentences) < 2:
        return None

    cluster = _pick_story_cluster(sentences, job)
    if not cluster:
        return None

    if len(cluster) == 1:
        sent = cluster[0]
        parts = re.split(r"\s+using\s+", sent, maxsplit=1, flags=re.I)
        situation = _trim_star_field(parts[0] if parts else sent)
        task = (
            _trim_star_field("using " + parts[1])
            if len(parts) == 2 and len(parts[1]) > 8
            else situation
        )
        action = _trim_star_field(sent)
        result = situation
        return {
            "situation": _ensure_grounded(situation, blob),
            "task": _ensure_grounded(task, blob),
            "action": _ensure_grounded(action, blob),
            "result": _ensure_grounded(result, blob),
        }

    classified = {k: [] for k in ("situation", "task", "action", "result")}
    for sent in cluster:
        classified[_classify_sentence(sent)].append(sent)

    situation = cluster[0]
    task = classified["task"][0] if classified["task"] else (
        cluster[1] if len(cluster) > 1 else cluster[0]
    )
    action_pool = classified["action"] or [
        s for s in cluster if chunk_action_verbs(s)
    ]
    action = max(action_pool, key=len) if action_pool else cluster[-1]
    result = classified["result"][-1] if classified["result"] else cluster[-1]

    grounded = {}
    for field, value in (
        ("situation", situation),
        ("task", task),
        ("action", action),
        ("result", result),
    ):
        grounded[field] = _ensure_grounded(value, blob)

    return {
        "situation": grounded["situation"],
        "task": grounded["task"],
        "action": grounded["action"],
        "result": grounded["result"],
    }


def _valid_req_phrase(word: str, *, from_tech_list: bool = False) -> bool:
    w = word.strip(".,;:()[]{}").lower()
    if len(w) < 4 or len(w) > 40:
        return False
    if "'" in w or w in _REQ_STOPWORDS:
        return False
    if not re.fullmatch(r"[a-z0-9][a-z0-9.+#/-]*", w):
        return False
    if w.isdigit():
        return False
    if from_tech_list:
        return True
    if _TECH_HINT.fullmatch(w):
        return True
    return len(w) >= 6 and w not in _REQ_STOPWORDS


def _requirement_phrases(job: dict[str, Any]) -> list[str]:
    """Extract meaningful technical requirements from job description."""
    blob = " ".join(
        str(job.get(k) or "")
        for k in ("requirements", "description", "responsibilities", "tech_stack", "keywords")
    )
                                                                  
    generic = {"the", "and", "for", "with", "you", "your", "our", "will", "can", "are", "have", "has", "been", "from", "this", "that", "they", "will", "would", "could", "should", "must", "need", "work", "working", "experience", "years", "strong", "good", "great", "excellent", "knowledge", "skills", "ability", "abilities", "proficient", "familiar", "understanding", "deep", "solid", "expert", "senior", "junior", "mid", "level", "role", "position", "job", "company", "team", "project", "projects", "environment", "development", "software", "engineer", "developer", "engineering", "build", "building", "develop", "developing", "create", "creating", "implement", "implementing", "design", "designing", "architect", "architecting", "optimize", "optimizing", "improve", "improving", "maintain", "maintaining", "support", "supporting", "deliver", "delivering", "drive", "driving", "lead", "leading", "manage", "managing", "own", "owning", "take", "taking", "ensure", "ensuring", "collaborate", "collaborating", "communicate", "communicating", "software", "engineer", "trainer", "python", "web", "full", "stack", "code", "coding", "programming", "programmer", "technical", "technology", "tech", "system", "systems", "application", "applications", "platform", "platforms", "service", "services", "solution", "solutions", "product", "products", "feature", "features", "tool", "tools", "framework", "frameworks", "library", "libraries", "api", "apis", "database", "databases", "cloud", "aws", "azure", "gcp", "docker", "kubernetes", "k8s", "ci", "cd", "cicd", "git", "agile", "scrum", "kanban", "jira", "confluence", "test", "testing", "unit", "integration", "e2e", "qa", "quality", "assurance", "security", "performance", "scalability", "reliability", "monitoring", "logging", "observability", "devops", "sre", "infrastructure", "automation", "scripting", "bash", "shell", "linux", "windows", "macos", "unix"}

                                                                              
    tech_terms = []
    for k in ("tech_stack", "keywords", "tags"):
        val = job.get(k)
        if isinstance(val, list):
            tech_terms.extend([str(v).strip().lower() for v in val if v])
        elif isinstance(val, str):
            tech_terms.extend([v.strip().lower() for v in val.split(",") if v.strip()])

    words = [w.strip(".,;:()[]{}").lower() for w in blob.split() if len(w) > 3]
    seen: list[str] = []
    blob_l = blob.lower()
    for m in _TECH_HINT.finditer(blob_l):
        term = m.group(0).lower()
        if term not in seen:
            seen.append(term)
    for w in tech_terms:
        if w not in seen and w not in generic and _valid_req_phrase(w, from_tech_list=True):
            seen.append(w)
    for w in words:
        if w not in seen and w not in generic and _valid_req_phrase(w):
            seen.append(w)
        if len(seen) >= 6:
            break
    return seen


def _best_cv_fact(story: dict[str, Any] | None) -> str:
    if not story:
        return ""
    for key in ("action", "result", "task", "situation"):
        part = _trim_star_field(str(story.get(key) or ""))
        if part and chunk_action_verbs(part):
            return part
    return _trim_star_field(str(story.get("action") or story.get("situation") or ""))


def _answer_for_company(*, company: str, title: str, story: dict[str, Any] | None) -> str:
    fact = _best_cv_fact(story)
    if not fact:
        return (
            f"I want to work at {company} as a {title} because the role matches "
            "the kind of work already on my CV."
        )[:4000]
    return (
        f"I want to work at {company} as a {title} because the role matches work "
        f"I have already done. For example, {fact}"
    )[:4000]


def _answer_for_behavioral(story: dict[str, Any] | None) -> str:
    if not story:
        return (
            "I would walk through one project from my CV using situation, task, "
            "action, and result."
        )
    sit = _trim_star_field(str(story.get("situation") or ""))
    task = _trim_star_field(str(story.get("task") or ""))
    action = _trim_star_field(str(story.get("action") or ""))
    result = _trim_star_field(str(story.get("result") or ""))
    unique: list[str] = []
    for part in (sit, task, action, result):
        if part and part not in unique:
            unique.append(part)
    if len(unique) == 1:
        return (
            "I would walk through this project from my CV using STAR. "
            f"{unique[0]}"
        )[:4000]
    parts = [
        f"Situation: {sit}" if sit else "",
        f"Task: {task}" if task else "",
        f"Action: {action}" if action else "",
        f"Result: {result}" if result else "",
    ]
    return " ".join(p for p in parts if p)[:4000]


def _answer_for_technical(*, phrase: str, stories: list[dict[str, Any]]) -> str:
    phrase_l = phrase.lower()
    chosen = None
    for story in stories:
        blob = " ".join(
            str(story.get(k) or "") for k in ("situation", "task", "action", "result")
        ).lower()
        if phrase_l in blob:
            chosen = story
            break
    if chosen is None and stories:
        chosen = stories[0]
    fact = _best_cv_fact(chosen)
    if not fact:
        return f"I would answer using a CV bullet that demonstrates {phrase}."
    return (
        f"When asked about {phrase}, I would describe this work from my CV: {fact}"
    )[:4000]


def _format_cents_label(cents: int | None, currency: str) -> str | None:
    if cents is None:
        return None
    amount = cents / 100
    cur = currency if len(currency) == 3 else "KES"
    if cur == "KES":
        if amount >= 1000:
            return f"KSh{int(round(amount / 1000))}k"
        return f"KSh{int(round(amount))}"
    if amount >= 1000:
        return f"{cur} {amount / 1000:.1f}k".rstrip("0").rstrip(".")
    return f"{cur} {int(round(amount))}"


def _negotiation_numbers(
    *,
    job: dict[str, Any],
    profile: dict[str, Any] | None,
) -> tuple[int | None, int | None, int | None, int | None, str]:
    def _as_int(value: Any) -> int | None:
        if value is None:
            return None
        try:
            n = int(value)
        except (TypeError, ValueError):
            return None
        return n if n >= 0 else None

    smin = _as_int(job.get("salary_min"))
    smax = _as_int(job.get("salary_max"))
    pmin = _as_int((profile or {}).get("salary_min"))
    pmax = _as_int((profile or {}).get("salary_max"))
    currency = str(job.get("salary_currency") or "KES")[:3].upper()
    if len(currency) != 3:
        currency = "KES"
    if pmax is not None:
        target = pmax
    elif pmin is not None and smax is not None:
        target = smax
    elif pmin is not None:
        target = pmin
    else:
        target = smax or smin
    walk = pmin if pmin is not None else smin
    return smin, smax, target, walk, currency


def _negotiation_script(
    *,
    company: str,
    title: str,
    currency: str,
    range_min: int | None,
    range_max: int | None,
    target: int | None,
    walk: int | None,
    fact: str,
) -> list[str]:
    points: list[str] = []
    t_lab = _format_cents_label(target, currency)
    w_lab = _format_cents_label(walk, currency)
    rmin = _format_cents_label(range_min, currency)
    rmax = _format_cents_label(range_max, currency)
    if t_lab:
        points.append(
            f"For the {title} role at {company}, I would name {t_lab} as my target, "
            "based on the compensation range in my profile."
        )
    else:
        points.append(
            f"For the {title} role at {company}, I would ask for the budget band "
            "before sharing a number."
        )
    if w_lab:
        points.append(
            f"My walk-away is {w_lab}. I would not accept below that floor."
        )
    if rmin and rmax and rmin != rmax:
        points.append(
            f"The job lists {rmin}–{rmax}. I would place my target inside that band "
            "if it overlaps my range."
        )
    elif rmin or rmax:
        listed = rmin or rmax
        points.append(
            f"The job lists {listed}. I would confirm whether that is a floor, mid, or ceiling."
        )
    else:
        points.append(
            "This job does not list a salary range, so I would confirm budget first, "
            "then share my target."
        )
    if fact:
        points.append(
            f"I would tie the number to the scope of work on my CV: {fact[:220]}"
        )
    return points[:8]


def generate_prep_heuristic(
    *,
    chunks: list[dict[str, Any]],
    job: dict[str, Any],
    profile: dict[str, Any] | None,
) -> dict[str, Any]:
                                                    
    company = (
        str(job.get("company") or "")
        .strip()
    )
    if not company:
                                                           
        for url_key in ("source_url", "application_url"):
            url = job.get(url_key)
            if url:
                try:
                    domain = urlparse(str(url)).netloc
                    if domain:
                                                                             
                        domain = domain.replace("www.", "")
                        parts = domain.split(".")
                                                                                                               
                        if len(parts) >= 2:
                            company = parts[-2].title()
                        else:
                            company = parts[0].title()
                        break
                except Exception:
                    pass
    if not company:
        company = "the company"

    title = (
        str(job.get("title") or job.get("role") or "")
        .strip()
        or "this role"
    )

    exp = rank_story_chunks(chunks)
    stories: list[dict[str, Any]] = []

    for c in exp[:4]:
        cid = str(c["id"])
        star = _parse_star_from_chunk(c, job)
        if not star:
            continue

        stories.append(
            {
                "title": _story_title(
                    c,
                    [
                        star["action"],
                        star["situation"],
                        *usable_story_sentences(str(c.get("content") or "")),
                    ],
                ),
                "situation": star["situation"],
                "task": star["task"],
                "action": star["action"],
                "result": star["result"],
                "chunk_ids": [cid],
            }
        )

    if not stories and chunks:
        for c in chunks:
            cid = str(c["id"])
            star = _parse_star_from_chunk(c, job)
            if star:
                stories = [
                    {
                        "title": _story_title(
                            c,
                            [
                                star["action"],
                                star["situation"],
                                *usable_story_sentences(str(c.get("content") or "")),
                            ],
                        ),
                        "situation": star["situation"],
                        "task": star["task"],
                        "action": star["action"],
                        "result": star["result"],
                        "chunk_ids": [cid],
                    }
                ]
                break

    if not stories:
        cid = str(chunks[0]["id"]) if chunks else "unknown"
        placeholder = "Relevant experience from uploaded CV."
        stories = [
            {
                "title": "CV experience",
                "situation": placeholder,
                "task": placeholder,
                "action": placeholder,
                "result": placeholder,
                "chunk_ids": [cid],
            }
        ]

    req = _requirement_phrases(job)
    lead_story = stories[0] if stories else None
    questions: list[dict[str, Any]] = [
        {
            "question": f"Why do you want to work at {company} as a {title}?",
            "suggested_answer": _answer_for_company(
                company=company, title=title, story=lead_story
            ),
            "category": "company",
            "chunk_ids": [str(s["chunk_ids"][0]) for s in stories[:2]],
        },
        {
            "question": "Walk me through a project using the STAR format.",
            "suggested_answer": _answer_for_behavioral(lead_story),
            "category": "behavioral",
            "chunk_ids": stories[0]["chunk_ids"] if stories else [],
        },
    ]
    hay = " ".join(str(c.get("content") or "") for c in exp).lower()
    for phrase in req[:6]:
        if len(questions) >= 12:
            break
        if phrase not in hay and not _TECH_HINT.search(phrase):
            continue
        questions.append(
            {
                "question": f"Tell me about a time you used {phrase} in a project.",
                "suggested_answer": _answer_for_technical(phrase=phrase, stories=stories),
                "category": "technical",
                "chunk_ids": stories[0]["chunk_ids"] if stories else [],
            }
        )

    smin, smax, target, walk, currency = _negotiation_numbers(
        job=job, profile=profile
    )
    chunk_ids = [str(s["chunk_ids"][0]) for s in stories[:3]]
    points = _negotiation_script(
        company=company,
        title=title,
        currency=currency,
        range_min=smin,
        range_max=smax,
        target=target,
        walk=walk,
        fact=_best_cv_fact(lead_story),
    )

    pack = {
        "questions": questions[:12],
        "star_stories": stories[:6],
        "negotiation": {
            "currency": currency if len(currency) == 3 else "KES",
            "range_min_cents": smin,
            "range_max_cents": smax,
            "target_cents": target,
            "walkaway_cents": walk,
            "talking_points": points[:8],
            "chunk_ids": chunk_ids,
        },
        "model_used": "heuristic-prep-v1",
    }
    return pack


                                            
_ = _overlap_tokens