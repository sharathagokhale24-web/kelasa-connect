from datetime import date, timedelta
from app.services.location import bounding_box, haversine_km
from app.services.matching import availability_points, score_match, wage_points


def test_haversine_sanity():
    # Hebbal to Yelahanka is ~7.2 km straight line
    dist = haversine_km(13.0358, 77.5970, 13.1007, 77.5963)
    assert 6.5 <= dist <= 8.0
    assert haversine_km(13.0, 77.5, 13.0, 77.5) == 0.0


def test_bounding_box_encloses_radius():
    min_lat, max_lat, min_lon, max_lon = bounding_box(13.0358, 77.5970, 15)
    assert min_lat < 13.0358 < max_lat
    assert min_lon < 77.5970 < max_lon


def test_T1_no_shared_skill_excluded():
    res = score_match(
        worker_skill_ids={1},
        worker_max_travel_km=15,
        worker_expected_wage=700,
        worker_availability_status="available",
        worker_available_from=None,
        job_skill_ids={2},
        job_daily_wage=800,
        job_start_date=date.today(),
        job_status="open",
        job_vacancies_left=1,
        distance_km=3,
    )
    assert res is None


def test_T2_beyond_max_travel_excluded():
    res = score_match(
        worker_skill_ids={1},
        worker_max_travel_km=15,
        worker_expected_wage=700,
        worker_availability_status="available",
        worker_available_from=None,
        job_skill_ids={1},
        job_daily_wage=800,
        job_start_date=date.today(),
        job_status="open",
        job_vacancies_left=1,
        distance_km=20,
    )
    assert res is None


def test_T3_wage_ten_percent_below_expected():
    pts = wage_points(offered_wage=630, expected_wage=700, weight=15)
    assert pts == 7.5
    assert wage_points(offered_wage=700, expected_wage=700, weight=15) == 15.0
    assert wage_points(offered_wage=500, expected_wage=700, weight=15) == 0.0
    # Zero expected wage must never raise ZeroDivisionError
    assert wage_points(offered_wage=500, expected_wage=0, weight=15) == 15.0


def test_ravi_worked_example_from_design():
    job_a = score_match(
        worker_skill_ids={1},
        worker_max_travel_km=15,
        worker_expected_wage=700,
        worker_availability_status="available",
        worker_available_from=None,
        job_skill_ids={1},
        job_daily_wage=750,
        job_start_date=date.today(),
        job_status="open",
        job_vacancies_left=2,
        distance_km=4,
    )
    job_b = score_match(
        worker_skill_ids={1},
        worker_max_travel_km=15,
        worker_expected_wage=700,
        worker_availability_status="available",
        worker_available_from=None,
        job_skill_ids={1},
        job_daily_wage=600,
        job_start_date=date.today(),
        job_status="open",
        job_vacancies_left=2,
        distance_km=12,
    )
    assert job_a.score == 100.0
    assert job_a.label == "excellent"
    assert job_b.score == 68.3
    assert job_b.label == "good"


def test_edge_case_max_travel_five_or_less():
    res = score_match(
        worker_skill_ids={1},
        worker_max_travel_km=5,
        worker_expected_wage=700,
        worker_availability_status="available",
        worker_available_from=None,
        job_skill_ids={1},
        job_daily_wage=700,
        job_start_date=date.today(),
        job_status="open",
        job_vacancies_left=1,
        distance_km=5,
    )
    assert res is not None
    assert res.location_pts == 30.0


def test_availability_edge_cases():
    today = date.today()
    assert availability_points("available", None, today, 15) == 15.0
    assert availability_points("busy", None, today, 15) == 0.0
    assert availability_points("busy", today + timedelta(days=2), today, 15) == 8.0
    assert availability_points("busy", today + timedelta(days=10), today, 15) == 0.0
