from dataclasses import dataclass
from datetime import date
from flask import current_app
from app.models import Application, Job, Location, Worker
from app.services.location import bounding_box, haversine_km


@dataclass
class MatchResult:
    score: float
    label: str           # 'excellent' | 'good' | 'fair' | 'low'
    skill_pts: float
    location_pts: float
    availability_pts: float
    wage_pts: float
    distance_km: float
    shared_skill_count: int
    required_skill_count: int
    shared_skill_ids: set[int]


def _cfg(name: str, default):
    try:
        return current_app.config.get(name, default)
    except RuntimeError:
        return default


def match_label(score: float) -> str:
    excellent = _cfg("MATCH_EXCELLENT_THRESHOLD", 80)
    good = _cfg("MATCH_GOOD_THRESHOLD", 60)
    min_score = _cfg("MATCH_MIN_DISPLAY_SCORE", 40)
    if score >= excellent:
        return "excellent"
    if score >= good:
        return "good"
    if score >= min_score:
        return "fair"
    return "low"


def availability_points(
    availability_status: str,
    available_from: date | None,
    job_start_date: date | None,
    weight: float | None = None,
) -> float:
    """Award full points if free by start date, ~half if within 3 days, else 0."""
    max_pts = float(weight if weight is not None else _cfg("MATCH_WEIGHT_AVAILABILITY", 15))
    target_date = job_start_date or date.today()

    if availability_status == "available":
        if available_from is None or available_from <= target_date:
            return max_pts
        gap_days = (available_from - target_date).days
        if gap_days <= 3:
            return round(max_pts * (8.0 / 15.0), 1)
        return 0.0

    # Status is 'busy': still award partial/full credit if they become free soon.
    if available_from is not None:
        gap_days = (available_from - target_date).days
        if gap_days <= 0:
            return max_pts
        if gap_days <= 3:
            return round(max_pts * (8.0 / 15.0), 1)
    return 0.0


def wage_points(offered_wage: float, expected_wage: float, weight: float | None = None) -> float:
    """Full points if offered >= expected; linear taper from 0.8x to 1.0x; 0 below 0.8x."""
    max_pts = float(weight if weight is not None else _cfg("MATCH_WEIGHT_WAGE", 15))
    offered = float(offered_wage or 0)
    expected = float(expected_wage or 0)

    if expected <= 0:
        return max_pts

    ratio = offered / expected
    if ratio >= 1.0:
        return max_pts
    if ratio < 0.8:
        return 0.0
    return round(max_pts * (ratio - 0.8) / 0.2, 1)


def score_match(
    worker_skill_ids: set[int],
    worker_max_travel_km: float,
    worker_expected_wage: float,
    worker_availability_status: str,
    worker_available_from: date | None,
    job_skill_ids: set[int],
    job_daily_wage: float,
    job_start_date: date | None,
    job_status: str,
    job_vacancies_left: int,
    distance_km: float,
    enforce_hard_filters: bool = True,
) -> MatchResult | None:
    """Pure, unit-testable rule-based 0–100 matching function."""
    shared = worker_skill_ids & job_skill_ids
    max_travel = max(1.0, float(worker_max_travel_km or 15))

    if enforce_hard_filters:
        if job_status != "open" or job_vacancies_left <= 0:
            return None
        if not job_skill_ids or not shared:
            return None
        if distance_km > max_travel:
            return None

    w_skill = float(_cfg("MATCH_WEIGHT_SKILL", 40))
    w_loc = float(_cfg("MATCH_WEIGHT_LOCATION", 30))
    w_avail = float(_cfg("MATCH_WEIGHT_AVAILABILITY", 15))
    w_wage = float(_cfg("MATCH_WEIGHT_WAGE", 15))
    full_km_cap = float(_cfg("MATCH_FULL_DISTANCE_KM", 5))

    if job_skill_ids:
        skill_pts = round(w_skill * len(shared) / len(job_skill_ids), 1)
    else:
        skill_pts = 0.0

    full_km = min(full_km_cap, max_travel)
    if distance_km <= full_km:
        location_pts = w_loc
    elif distance_km >= max_travel:
        location_pts = 0.0
    else:
        location_pts = round(w_loc * (1.0 - (distance_km - full_km) / (max_travel - full_km)), 1)

    avail_pts = availability_points(
        worker_availability_status, worker_available_from, job_start_date, weight=w_avail
    )
    w_pts = wage_points(job_daily_wage, worker_expected_wage, weight=w_wage)

    total = round(min(100.0, skill_pts + location_pts + avail_pts + w_pts), 1)
    return MatchResult(
        score=total,
        label=match_label(total),
        skill_pts=skill_pts,
        location_pts=location_pts,
        availability_pts=avail_pts,
        wage_pts=w_pts,
        distance_km=round(distance_km, 1),
        shared_skill_count=len(shared),
        required_skill_count=len(job_skill_ids),
        shared_skill_ids=shared,
    )


def compute_worker_job_match(
    worker: Worker, job: Job, enforce_hard_filters: bool = True
) -> MatchResult | None:
    """Compute a MatchResult for ORM Worker and Job objects."""
    if not worker or not job or not worker.location or not job.location:
        return None
    if job.is_expired and enforce_hard_filters:
        return None
    if enforce_hard_filters and (not job.employer or not job.employer.user or not job.employer.user.is_active):
        return None

    distance = haversine_km(
        worker.location.latitude,
        worker.location.longitude,
        job.location.latitude,
        job.location.longitude,
    )
    return score_match(
        worker_skill_ids=worker.skill_ids,
        worker_max_travel_km=worker.max_travel_km,
        worker_expected_wage=float(worker.expected_daily_wage),
        worker_availability_status=worker.availability_status,
        worker_available_from=worker.available_from,
        job_skill_ids=job.skill_ids,
        job_daily_wage=float(job.daily_wage),
        job_start_date=job.start_date,
        job_status=job.status,
        job_vacancies_left=job.vacancies_left,
        distance_km=distance,
        enforce_hard_filters=enforce_hard_filters,
    )


def recommend_jobs(worker: Worker, limit: int = 20) -> list[tuple[Job, MatchResult]]:
    """Return ranked (Job, MatchResult) pairs for a worker excluding already-applied jobs."""
    from app.extensions import db
    from app.models import Employer, JobSkill, User

    worker_skills = worker.skill_ids
    if not worker_skills or not worker.location:
        return []

    min_lat, max_lat, min_lon, max_lon = bounding_box(
        worker.location.latitude, worker.location.longitude, worker.max_travel_km
    )

    existing_job_ids = {
        app.job_id
        for app in Application.query.filter_by(worker_id=worker.worker_id).all()
        if app.status != "withdrawn"
    }

    candidates = (
        db.session.query(Job)
        .join(Location, Job.location_id == Location.location_id)
        .join(Employer, Job.employer_id == Employer.employer_id)
        .join(User, Employer.user_id == User.user_id)
        .join(JobSkill, Job.job_id == JobSkill.job_id)
        .filter(
            Job.status == "open",
            Job.workers_hired < Job.workers_needed,
            User.is_active_account.is_(True),
            User.is_deleted.is_(False),
            JobSkill.skill_id.in_(worker_skills),
            Location.latitude.between(min_lat, max_lat),
            Location.longitude.between(min_lon, max_lon),
        )
        .distinct()
        .all()
    )

    min_display = float(_cfg("MATCH_MIN_DISPLAY_SCORE", 40))
    ranked: list[tuple[Job, MatchResult]] = []
    for job in candidates:
        if job.job_id in existing_job_ids:
            continue
        result = compute_worker_job_match(worker, job, enforce_hard_filters=True)
        if result and result.score >= min_display:
            ranked.append((job, result))

    ranked.sort(key=lambda pair: (pair[1].score, pair[0].created_at), reverse=True)
    return ranked[:limit]


def recommend_workers(job: Job, limit: int = 25) -> list[tuple[Worker, MatchResult]]:
    """Return ranked (Worker, MatchResult) pairs for an employer's job."""
    from app.extensions import db
    from app.models import User, WorkerSkill

    job_skills = job.skill_ids
    if not job_skills or not job.location or not job.is_open_for_applications:
        return []

    existing_worker_ids = {
        app.worker_id
        for app in Application.query.filter_by(job_id=job.job_id).all()
        if app.status != "withdrawn"
    }

    candidates = (
        db.session.query(Worker)
        .join(User, Worker.user_id == User.user_id)
        .join(WorkerSkill, Worker.worker_id == WorkerSkill.worker_id)
        .filter(
            User.is_active_account.is_(True),
            User.is_deleted.is_(False),
            WorkerSkill.skill_id.in_(job_skills),
        )
        .distinct()
        .all()
    )

    min_display = float(_cfg("MATCH_MIN_DISPLAY_SCORE", 40))
    ranked: list[tuple[Worker, MatchResult]] = []
    for worker in candidates:
        if worker.worker_id in existing_worker_ids:
            continue
        result = compute_worker_job_match(worker, job, enforce_hard_filters=True)
        if result and result.score >= min_display:
            ranked.append((worker, result))

    ranked.sort(key=lambda pair: (pair[1].score, pair[0].created_at), reverse=True)
    return ranked[:limit]
