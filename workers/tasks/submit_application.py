"""Celery task: SubmitApplication — Playwright submit after HG-4 approval."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from agents.submit_verify import run_submit_verify
from celery_app import app
from db import (
    connect,
    insert_notification,
    load_application,
    load_job_for_user,
    load_profile_for_user,
    load_user_contact,
    mark_application_submit_failed,
    mark_application_submitted,
)
from storage import upload_bytes

logger = logging.getLogger(__name__)


def _is_emergency_stopped(user_id: str) -> bool:
    """Redis flag set by POST /automation/emergency-stop (P10.3)."""
    try:
        import redis

        from config import settings

                                                                
        url = getattr(settings, "celery_broker_url", "") or "redis://localhost:6379/0"
        client = redis.Redis.from_url(url, decode_responses=True)
        try:
            return client.get(f"jobautomater:submit_stop:{user_id}") == "1"
        finally:
            client.close()
    except Exception:                
                                                                                       
                                                                             
        logger.warning("emergency_stop_check_failed")
        return False


class SubmitApplicationJob(BaseModel):
    application_id: str = Field(..., min_length=36, max_length=36)
    user_id: str = Field(..., min_length=36, max_length=36)
    approved_at: str = Field(..., min_length=10)

    model_config = {"extra": "forbid"}


def process_submit_application(payload: dict[str, Any]) -> dict[str, Any]:
                                            
    if not payload.get("approved_at"):
        logger.warning("submit_rejected reason=missing_approved_at")
        return {"status": "error", "error": "missing_approved_at"}

    user_id = str(payload.get("user_id") or "")
    if user_id and _is_emergency_stopped(user_id):
        logger.warning("submit_rejected reason=emergency_stop")
        return {"status": "error", "error": "emergency_stop"}

    try:
        job = SubmitApplicationJob.model_validate(payload)
    except ValidationError:
        logger.warning("submit_rejected reason=invalid_payload")
        return {"status": "error", "error": "invalid_payload"}

                            
    try:
        datetime.fromisoformat(job.approved_at.replace("Z", "+00:00"))
    except ValueError:
        return {"status": "error", "error": "invalid_approved_at"}

    with connect() as conn:
        app_row = load_application(
            conn, application_id=job.application_id, user_id=job.user_id
        )
        if app_row is None:
            return {"status": "error", "error": "application_not_found"}
        if app_row.get("approved_at") is None:
            logger.warning("submit_rejected reason=row_not_approved")
            return {"status": "error", "error": "not_approved"}

        job_row = load_job_for_user(
            conn, job_id=str(app_row["job_id"]), user_id=job.user_id
        )
        if job_row is None:
            return {"status": "error", "error": "job_not_found"}

        profile = load_profile_for_user(conn, job.user_id) or {}
        contact = load_user_contact(conn, job.user_id) or {}
                                                                   
        if contact.get("email"):
            profile = {
                **profile,
                "email": contact["email"],
                "full_name": contact.get("name") or profile.get("full_name"),
            }
            parts = str(contact.get("name") or "").split()
            if parts and not profile.get("first_name"):
                profile["first_name"] = parts[0]
                profile["last_name"] = " ".join(parts[1:]) if len(parts) > 1 else ""
        result = run_submit_verify(
            application=app_row,
            job=job_row,
            approved_at=job.approved_at,
            profile=profile,
        )
        if result is None:
            return {"status": "error", "error": "empty_result"}

        shot_key: str | None = None
        if result.screenshot_bytes:
            shot_key = (
                f"applications/{job.user_id}/{job.application_id}/"
                f"confirmation.png"
            )
            upload_bytes(
                key=shot_key,
                body=result.screenshot_bytes,
                content_type="image/png",
            )

        if result.status == "submitted":
            if not shot_key:
                                                                         
                mark_application_submit_failed(
                    conn,
                    application_id=job.application_id,
                    user_id=job.user_id,
                    error_code="screenshot_required",
                )
                try:
                    insert_notification(
                        conn,
                        user_id=job.user_id,
                        type_="submit_failed",
                        title="Submission failed",
                        message=(
                            f"Could not confirm submission of "
                            f"{job_row.get('title') or 'your application'}"
                        ),
                        data={
                            "application_id": job.application_id,
                            "job_id": str(app_row["job_id"]),
                            "error": "screenshot_required",
                        },
                        priority=2,
                    )
                except Exception:                
                    logger.exception(
                        "submit_notify_failed application_id=%s",
                        job.application_id,
                    )
                return {"status": "error", "error": "screenshot_required"}
            mark_application_submitted(
                conn,
                application_id=job.application_id,
                user_id=job.user_id,
                submitted_via=result.submitted_via,
                external_application_id=result.external_application_id,
                confirmation_screenshot_url=shot_key,
            )
            try:
                insert_notification(
                    conn,
                    user_id=job.user_id,
                    type_="application_confirmation",
                    title="Application submitted",
                    message=(
                        f"{job_row.get('title') or 'Your application'} at "
                        f"{job_row.get('company') or 'the company'} was submitted"
                    ),
                    data={
                        "application_id": job.application_id,
                        "job_id": str(app_row["job_id"]),
                        "submitted_via": result.submitted_via,
                    },
                    priority=1,
                )
            except Exception:
                logger.exception(
                    "submit_success_notify_failed application_id=%s",
                    job.application_id,
                )
            logger.info(
                "submit_ok application_id=%s via=%s",
                job.application_id,
                result.submitted_via,
            )
            return {
                "status": "ok",
                "application_id": job.application_id,
                "submitted_via": result.submitted_via,
            }

        err = result.error or result.status
        mark_application_submit_failed(
            conn,
            application_id=job.application_id,
            user_id=job.user_id,
            error_code=err,
            confirmation_screenshot_url=shot_key,
        )
        try:
            insert_notification(
                conn,
                user_id=job.user_id,
                type_="submit_failed",
                title="Submission failed",
                message=(
                    f"Could not submit "
                    f"{job_row.get('title') or 'your application'}"
                ),
                data={
                    "application_id": job.application_id,
                    "job_id": str(app_row["job_id"]),
                    "error": err,
                },
                priority=2,
            )
        except Exception:                
            logger.exception(
                "submit_notify_failed application_id=%s",
                job.application_id,
            )
                                                                   
        logger.warning(
            "submit_failed application_id=%s error=%s",
            job.application_id,
            err,
        )
        return {"status": "error", "error": err}


@app.task(
    name="tasks.submit_application",
    bind=True,
    max_retries=1,
    default_retry_delay=30,
)
def submit_application(
    self,
    payload: dict[str, Any] | None = None,
    **kwargs: Any,
) -> dict[str, Any]:
    data: dict[str, Any] = {}
    if isinstance(payload, dict):
        data.update(payload)
    data.update(kwargs)
    try:
        return process_submit_application(data)
    except ValidationError:
        raise
    except Exception as exc:
        raise self.retry(exc=exc) from exc
