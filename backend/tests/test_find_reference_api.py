"""Acceptance tests for recovering a lost booking reference (US-03 extension)."""

from datetime import date

import pytest

from app.api.bookings import get_reference_lookup_throttle
from app.main import app
from app.models import Booking, BookingStatus
from app.services.login_throttle import LoginThrottle
from app.services.reference_recovery_service import normalise_name, normalise_phone

URL = "/api/bookings/find-reference"
NO_MATCH = "No booking matches those details."


def _booking(reference, name, phone, pickup_date, status=BookingStatus.PENDING):
    return Booking(
        reference=reference,
        donor_name=name,
        contact_number=phone,
        address_text="11 Kohuhu Lane, Westgate, AU, New Zealand",
        latitude=-36.818826,
        longitude=174.609864,
        pickup_date=pickup_date,
        size="medium",
        quantity=1,
        estimated_weight_kg=15,
        estimated_volume_l=60,
        status=status,
    )


@pytest.fixture()
def throttle():
    """A fresh throttle per test so failures from one test never block another."""
    fresh = LoginThrottle(max_failures=5, window_seconds=900)
    app.dependency_overrides[get_reference_lookup_throttle] = lambda: fresh
    return fresh


@pytest.fixture()
def bookings(db_session):
    rows = [
        _booking("KR-FIND-ONE", "Aroha Smith", "021 555 0101", date(2026, 12, 3)),
        _booking("KR-OTHER-DONOR", "Ben Taylor", "022 444 0202", date(2026, 12, 3)),
        _booking("KR-SAME-PHONE-LATER", "Aroha Smith", "021 555 0101", date(2026, 12, 10)),
    ]
    db_session.add_all(rows)
    db_session.commit()
    return rows


def _body(name="Aroha Smith", phone="021 555 0101", pickup="2026-12-03"):
    return {"donor_name": name, "contact_number": phone, "pickup_date": pickup}


def test_matching_details_return_only_that_reference(client, throttle, bookings):
    response = client.post(URL, json=_body())
    assert response.status_code == 200
    assert response.json() == {
        "bookings": [{"reference": "KR-FIND-ONE", "pickup_date": "2026-12-03", "status": "pending"}]
    }
    # No address, phone or other donor's booking leaks into the answer.
    for private_value in ("Kohuhu", "0101", "KR-OTHER-DONOR", "KR-SAME-PHONE-LATER"):
        assert private_value not in response.text


@pytest.mark.parametrize(
    ("name", "phone"),
    [
        ("  aroha   SMITH ", "021 555 0101"),
        ("Aroha Smith", "0215550101"),
        ("Aroha Smith", "+64 21 555 0101"),
        ("Aroha Smith", "(021) 555-0101"),
    ],
)
def test_case_spacing_and_phone_format_do_not_matter(client, throttle, bookings, name, phone):
    response = client.post(URL, json=_body(name=name, phone=phone))
    assert response.status_code == 200
    assert response.json()["bookings"][0]["reference"] == "KR-FIND-ONE"


@pytest.mark.parametrize(
    "body",
    [
        _body(name="Aroha Smyth"),
        _body(phone="021 555 0102"),
        _body(pickup="2026-12-04"),
        _body(name="Ben Taylor"),  # another donor's name with Aroha's phone and date
    ],
)
def test_any_wrong_detail_gives_the_same_generic_404(client, throttle, bookings, body):
    response = client.post(URL, json=body)
    assert response.status_code == 404
    assert response.json() == {"detail": NO_MATCH}


def test_two_bookings_on_the_same_day_are_both_returned(client, throttle, bookings, db_session):
    db_session.add(
        _booking(
            "KR-FIND-TWO",
            "Aroha Smith",
            "+64215550101",
            date(2026, 12, 3),
            BookingStatus.APPROVED,
        )
    )
    db_session.commit()
    response = client.post(URL, json=_body())
    assert response.status_code == 200
    assert [item["reference"] for item in response.json()["bookings"]] == [
        "KR-FIND-ONE",
        "KR-FIND-TWO",
    ]


@pytest.mark.parametrize(
    "body",
    [
        _body(name=""),
        _body(phone=""),
        _body(name="x" * 121),
        _body(phone="1" * 33),
        _body(pickup="not-a-date"),
    ],
)
def test_bad_input_is_rejected_before_lookup(client, throttle, body):
    assert client.post(URL, json=body).status_code == 422


def test_five_wrong_attempts_block_the_sixth_even_with_correct_details(client, throttle, bookings):
    for attempt in range(5):
        wrong = client.post(URL, json=_body(name=f"Guess {attempt}"))
        assert wrong.status_code == 404
    blocked = client.post(URL, json=_body())
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_guessing_one_phone_from_many_clients_is_still_limited(throttle):
    """The phone key is counted on its own, so rotating IP addresses does not help."""
    phone_key = f"phone:{normalise_phone('+64 21 555 0101')}"
    for _ in range(5):
        throttle.record_failure(phone_key)
    assert throttle.is_blocked("phone:0215550101")


def test_success_does_not_count_as_a_failure(client, throttle, bookings):
    for _ in range(6):
        assert client.post(URL, json=_body()).status_code == 200


def test_normalisers():
    assert normalise_phone("+64 21-555 0101") == "0215550101"
    assert normalise_phone("64215550101") == "0215550101"
    assert normalise_phone("(09) 123 4567") == "091234567"
    assert normalise_name("  Aroha\tSMITH  ") == "aroha smith"
