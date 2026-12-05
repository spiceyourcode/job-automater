"""P13.1 Interview prep — HG-9 STAR grounding tests."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import pytest
from pydantic import ValidationError

from agents.interview_prep.heuristic import generate_prep_heuristic
from agents.interview_prep.schema import assert_star_grounded, validate_prep
from tasks.interview_prep import InterviewPrepJob, process_interview_prep

CHUNK_A = {
    "id": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
    "content": (
        "Built REST APIs with FastAPI and PostgreSQL at Acme Corp from 2020 to 2023. "
        "Led a migration of billing services. Reduced incident volume for production."
    ),
    "section_type": "experience",
    "chunk_index": 0,
}

JOB = {
    "id": "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
    "title": "Senior Python Engineer",
    "company": "Nimbus",
    "description": "FastAPI role with PostgreSQL",
    "requirements": "FastAPI PostgreSQL production",
    "salary_min": 12000000,
    "salary_max": 16000000,
    "salary_currency": "USD",
}


LINKEDIN_BLOB = (
    "https://www.linkedin.com/in/frankline-omari-55a913241. "
    "https://www.linkedin.com/in/frankline-omari-55a913241. "
    "Collaborate with developers and stakeholders, document technical changes "
    "and maintain Git-based workflows. "
    "Built web applications, backend services and REST APIs using React, "
    "JavaScript, Python, Django and Node.js. "
    "Delivered practical STEM training, prepared learning materials and guided "
    "learners through technical projects."
)

NOISY_CV_CHUNK = {
    "id": "dddddddd-dddd-4ddd-8ddd-dddddddddddd",
    "section_type": "body",
    "content": LINKEDIN_BLOB,
}


def test_heuristic_avoids_title_noise_questions():
    noisy_chunks = [
        {
            "id": "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
            "section_type": "body",
            "content": (
                "Name Person\nemail@example.com\n"
                "Fundamentals of Generative AI - Microsoft Jun 2024\n"
                "LifeJar Goal Saver - Finance platform\n"
                "- RESTful routing, Eloquent ORM, migrations."
            ),
        },
        {
            "id": CHUNK_A["id"],
            "section_type": "projects",
            "content": CHUNK_A["content"],
        },
    ]
    job = {**JOB, "title": "Software Engineer, AI Coding Tasks", "description": "We are hiring."}
    pack = generate_prep_heuristic(chunks=noisy_chunks, job=job, profile=None)
    assert "Connect your uploaded experience" not in pack["questions"][0]["suggested_answer"]
    tech_qs = [q["question"] for q in pack["questions"] if q["category"] == "technical"]
    assert not any("worked with tasks" in q.lower() for q in tech_qs)
    assert not any(" used know " in q.lower() for q in tech_qs)
    assert "body story" not in pack["star_stories"][0]["title"].lower()
    star = pack["star_stories"][0]
    assert star["action"].count("●") == 0
    assert len(star["action"]) < 500


def test_heuristic_prep_is_grounded():
    pack = generate_prep_heuristic(
        chunks=[CHUNK_A], job=JOB, profile={"salary_min": 11000000}
    )
    assert pack is not None
    model = validate_prep(pack)
    assert_star_grounded(model, [CHUNK_A])
    assert model.negotiation.currency == "USD"
    assert model.negotiation.range_min_cents == 12000000
    assert isinstance(model.negotiation.target_cents, int) or model.negotiation.target_cents is None


def test_heuristic_filters_linkedin_and_writes_answers():
    job = {
        **JOB,
        "title": "Database Software Engineer",
        "company": "Neptune Software Ltd",
        "salary_min": None,
        "salary_max": None,
        "salary_currency": "KES",
        "description": "Database software engineer building APIs.",
        "requirements": "Python Django REST",
    }
    pack = generate_prep_heuristic(
        chunks=[NOISY_CV_CHUNK],
        job=job,
        profile={"salary_min": 8_000_000, "salary_max": 15_000_000},
    )
    company_q = pack["questions"][0]
    assert "linkedin.com" not in company_q["suggested_answer"].lower()
    assert company_q["suggested_answer"].count("linkedin.com") == 0
    assert "Why do you want" in company_q["question"]
    assert "Neptune Software Ltd" in company_q["suggested_answer"]
    assert "Database Software Engineer" in company_q["suggested_answer"]
    assert "I want to work" in company_q["suggested_answer"]
    assert "STEM training" not in company_q["suggested_answer"]

    star = pack["star_stories"][0]
    blob = f"{star['situation']} {star['task']} {star['action']} {star['result']}".lower()
    assert "linkedin.com" not in blob
    assert blob.count("https://") == 0
    assert "built web applications" in blob
    assert "stem training" not in star["situation"].lower()
    assert star["situation"] != star["task"] or "built" in star["action"].lower()

    nego = pack["negotiation"]
    assert nego["range_min_cents"] is None
    assert nego["range_max_cents"] is None
    assert nego["target_cents"] == 15_000_000
    assert nego["walkaway_cents"] == 8_000_000
    assert nego["currency"] == "KES"
    script = " ".join(nego["talking_points"]).lower()
    assert "ksh150k" in script.replace(" ", "") or "150k" in script
    assert "walk-away" in script or "walk away" in script
    assert not script.startswith("built web applications")
    assert "target" in script


def test_star_cluster_stays_on_one_project():
    pack = generate_prep_heuristic(chunks=[CHUNK_A], job=JOB, profile=None)
    star = pack["star_stories"][0]
    for field in ("situation", "task", "action", "result"):
        assert "linkedin" not in star[field].lower()
    assert "fastapi" in star["action"].lower() or "fastapi" in star["situation"].lower()
    assert "stem" not in star["result"].lower()


def test_payload_rejects_extra_fields():
    with pytest.raises(ValidationError):
        InterviewPrepJob.model_validate(
            {
                "application_id": "11111111-1111-4111-8111-111111111111",
                "user_id": "22222222-2222-4222-8222-222222222222",
                "job_id": "33333333-3333-4333-8333-333333333333",
                "cv_text": "secret",
            }
        )


def test_process_skips_other_users_application():
    with (
        patch("tasks.interview_prep.connect") as mock_connect,
        patch("tasks.interview_prep.load_application", return_value=None),
    ):
        mock_connect.return_value.__enter__.return_value = MagicMock()
        result = process_interview_prep(
            {
                "application_id": "11111111-1111-4111-8111-111111111111",
                "user_id": "22222222-2222-4222-8222-222222222222",
                "job_id": "33333333-3333-4333-8333-333333333333",
            }
        )
    assert result["status"] == "error"
    assert result["error"] == "application_not_found"


def test_ungrounded_star_fails_validation():
    with pytest.raises(Exception):              
        pack = validate_prep(
            {
                "questions": [
                    {
                        "question": "Why this company?",
                        "suggested_answer": "Because FastAPI at Acme Corp.",
                        "category": "company",
                        "chunk_ids": [CHUNK_A["id"]],
                    }
                ],
                "star_stories": [
                    {
                        "title": "Fake",
                        "situation": "I invented a unicorn IPO at FakeCorp.",
                        "task": "Invented quantum compilers overnight.",
                        "action": "Sold a made-up product to NASA.",
                        "result": "Became fictional CEO.",
                        "chunk_ids": [CHUNK_A["id"]],
                    }
                ],
                "negotiation": {
                    "currency": "USD",
                    "range_min_cents": 1,
                    "range_max_cents": 2,
                    "target_cents": 2,
                    "walkaway_cents": 1,
                    "talking_points": ["FastAPI"],
                    "chunk_ids": [CHUNK_A["id"]],
                },
                "model_used": "test",
            }
        )
        assert_star_grounded(pack, [CHUNK_A])
