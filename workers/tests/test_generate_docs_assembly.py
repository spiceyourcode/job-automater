"""P9.5 document assembler — structured sections + auto-accepted traces."""

from __future__ import annotations

from agents.generate_docs.assemble import assemble_sections, format_contact_lines
from agents.generate_docs.heuristic import generate_from_chunks
from agents.generate_docs.schema import assert_grounded_in_chunks, validate_generated

FRANKLINE_CHUNKS = [
    {
        "id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
        "section_type": "body",
        "content": (
            "Frankline Omari\nfranklineomari@gmail.com +254792873281 Nakuru\n"
            "● CyberTalents Cybersecurity |CyberTalents\n"
            "● Fundamentals of Generative AI - Microsoft Jun 2024\n"
            "● Fundamentals of Machine Learning - Microsoft Jun 2024\n"
        ),
    },
    {
        "id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
        "section_type": "projects",
        "content": (
            "Online Shop - E-Commerce API Platform\n"
            "Repo: https://github.com/spiceyourcode/Online-shop\n"
            "Django REST backend with product catalogue, authentication, cart, "
            "and order management APIs.\n"
            "PostgreSQL-backed service layer with REST endpoints for checkout."
        ),
    },
    {
        "id": "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
        "section_type": "experience",
        "content": (
            "Software engineer with 3 years of experience designing and building "
            "secure backend services and REST APIs for healthcare and e-commerce."
        ),
    },
]

JOB = {
    "title": "ICT MANAGER",
    "company": "Brites Management Services Limited",
    "description": "ICT leadership, backend APIs, PostgreSQL, integrations.",
    "requirements": "REST PostgreSQL Django leadership",
}

PROFILE = {
    "preferred_locations": [
        {"city": "Nakuru", "country": "Kenya", "remoteOk": True},
    ],
}

CONTACT = {"name": "Frankline Omari", "email": "franklineomari@gmail.com"}


def test_format_contact_skips_json_blob():
    lines = format_contact_lines(PROFILE, CONTACT)
    assert any("franklineomari@gmail.com" in ln for ln in lines)
    assert any("Nakuru" in ln for ln in lines)
    assert not any("remoteOk" in ln and "{" in ln for ln in lines)


def test_assembler_puts_certs_separate_from_experience():
    sections, traces, _ = assemble_sections(chunks=FRANKLINE_CHUNKS, job=JOB)
    exp = " ".join(sections.get("experience") or []).lower()
    assert "fundamentals of generative" not in exp
    assert sections.get("certifications")
    assert all(t["status"] == "accepted" for t in traces)
    assert len(traces) <= 50


def test_cover_letter_not_cert_only():
    docs = generate_from_chunks(
        chunks=FRANKLINE_CHUNKS,
        job=JOB,
        profile=PROFILE,
        contact=CONTACT,
        cl_template="classic",
    )
    pack = validate_generated(docs)
    assert_grounded_in_chunks(pack, FRANKLINE_CHUNKS)
    assert "CyberTalents" not in pack.cover_letter or "Django" in pack.cover_letter
    assert "●" not in pack.cover_letter
    assert "fundamentals of generative" not in pack.tailored_cv.lower().split("work experience")[0]
    assert len(pack.cover_letter) > 280
    assert "Relevant experience" in pack.cover_letter
    assert pack.cover_letter.lower().count("django") >= 1 or "postgresql" in pack.cover_letter.lower()


COMPLETE_CHUNKS = [
    {
        "id": "11111111-1111-4111-8111-111111111111",
        "section_type": "summary",
        "content": (
            "FRANKLINE OMARI ATUTI\n"
            "Database Software Engineer | Full-Stack Developer\n"
            "Email: franklineomari@gmail.com | Phone/WhatsApp: +254792873281 | "
            "LinkedIn: https://www.linkedin.com/in/frankline-omari-55a913241 | "
            "GitHub: https://github.com/spiceyourcode | "
            "Portfolio: https://terminal-bloom.vercel.app\n"
            "PROFESSIONAL SUMMARY\n"
            "Full-Stack Software Developer with a BSc in Computer Science and experience "
            "building web applications, backend services and API integrations. Skilled in "
            "React, Next.js, Python, Django, FastAPI, Node.js, TypeScript and SQL. "
            "Experienced in AI integration, database development, application security, "
            "testing and maintaining live client systems."
        ),
    },
    {
        "id": "22222222-2222-4222-8222-222222222222",
        "section_type": "experience",
        "content": (
            "WORK EXPERIENCE\n"
            "Full Stack Developer | Sharpmind Web\n"
            "Remote / Kenya | December 2025 – Present\n"
            "Develop and maintain web product"
        ),
    },
    {
        "id": "33333333-3333-4333-8333-333333333333",
        "section_type": "projects",
        "content": (
            "PROJECTS\n"
            "MediMap Care – Healthcare Application\n"
            "React, TypeScript, Node.js, Express, Supabase, PostgreSQL\n"
            "Developed healthcare application components and REST API integrations.\n"
            "Worked with JWT authentication, Zod validation, Google Places and Jest tests.\n"
            "Team project awarded second place at the Tech Hut Learnathon.\n"
            "Django Online Shop – E-commerce Backend\n"
            "Python, Django REST Framework, SQL, React, TypeScript\n"
            "Developed REST APIs and database functionality for product catalogue and checkout workflows.\n"
            "Contact Manager: Node.js, Express"
        ),
    },
    {
        "id": "44444444-4444-4444-8444-444444444444",
        "section_type": "education",
        "content": (
            "EDUCATION\n"
            "Chuka University, Kenya - Second Class Upper Honors\n"
            "Bachelor of Science in Computer Science\n"
            "Njoro Boys High School\n"
            "High School Diploma B plain"
        ),
    },
    {
        "id": "55555555-5555-4555-8555-555555555555",
        "section_type": "certifications",
        "content": (
            "CERTIFICATIONS\n"
            "Microsoft Certified: Azure Developer Associate - Microsoft (cloud infrastructure)\n"
            "Postman API Fundamentals Student Expert - Badgr\n"
            "Cisco Networking Essentials - Cisco\n"
            "CyberTalents Cybersecurity - CyberTalents\n"
            "Software Development Cohort V - Power Learn Project"
        ),
    },
    {
        "id": "66666666-6666-4666-8666-666666666666",
        "section_type": "skills",
        "content": (
            "TECHNICAL SKILLS\n"
            "Languages: Python, JavaScript, TypeScript, PHP, SQL.\n"
            "Frontend: React, Next.js, HTML5, CSS3, Vite.\n"
            "Backend: Django, Django REST Framework, FastAPI, Node.js, Express, Hono, Fastify.\n"
            "Databases: PostgreSQL, MySQL, MongoDB, SQLite, Supabase, Redis, pgvector.\n"
            "AI & Automation: OpenAI, Gemini, LangGraph, LLM integration, RAG, embeddings.\n"
            "APIs & Security: REST APIs, Postman, JWT, role-based access, webhooks.\n"
            "Testing & DevOps: pytest, Jest, Vitest, Git, GitHub, Docker, GitHub Actions, Linux, Azure, CI/CD.\n"
            "Voice & Real-Time: Deepgram, ElevenLabs, Telnyx, Socket.IO, WebSockets."
        ),
    },
    {
        "id": "77777777-7777-4777-8777-777777777777",
        "section_type": "volunteer",
        "content": (
            "VOLUNTEER EXPERIENCE\n"
            "STEM Trainer | Women In Steam\n"
            "2025 – Present\n"
            "Train learners on practical technology concepts."
        ),
    },
    {
        "id": "88888888-8888-4888-8888-888888888888",
        "section_type": "achievements",
        "content": (
            "ACHIEVEMENTS\n"
            "MediMap Care — 2nd place, Tech Hut Learnathon (team)"
        ),
    },
    {
        "id": "99999999-9999-4999-8999-999999999999",
        "section_type": "languages",
        "content": "LANGUAGES\nEnglish & Swahili fluent/ Spanish basic",
    },
]


def test_complete_cv_keeps_all_master_sections():
    docs = generate_from_chunks(
        chunks=COMPLETE_CHUNKS,
        job=JOB,
        profile=PROFILE,
        contact={"name": "Frankline Omari", "email": "franklineomari@gmail.com"},
        cv_template="classic",
    )
    pack = validate_generated(docs)
    assert_grounded_in_chunks(pack, COMPLETE_CHUNKS)
    cv = pack.tailored_cv
    for heading in (
        "WORK EXPERIENCE",
        "PROJECTS",
        "EDUCATION",
        "TECHNICAL SKILLS",
        "CERTIFICATIONS",
        "VOLUNTEER EXPERIENCE",
        "ACHIEVEMENTS",
        "LANGUAGES",
    ):
        assert heading in cv, heading
    assert "Sharpmind" in cv
    assert "MediMap" in cv
    assert "Chuka University" in cv
    assert "Njoro Boys" in cv
    assert "Azure Developer" in cv
    assert "Languages: Python" in cv
    assert "Women In Steam" in cv
    assert "2nd place" in cv
    assert "Swahili" in cv
    assert "Spanish" in cv
    assert "github.com/spiceyourcode" in cv.lower()
    assert "terminal-bloom.vercel.app" in cv.lower()
    assert pack.bullet_traces
