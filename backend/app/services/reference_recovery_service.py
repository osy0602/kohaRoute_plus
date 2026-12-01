"""Recover a lost booking reference from details only the donor knows (US-03 extension).

The donor gives the name and phone number used on the booking plus the pickup date they
chose. All three must match the same booking. A mismatch gives one generic answer, so the
endpoint never says which field was wrong or whether a phone number exists.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Booking

NO_MATCH_MESSAGE = "No booking matches those details."


class ReferenceNotFoundError(LookupError):
    """Raised when no booking matches all of the given details."""


@dataclass(frozen=True)
class RecoveredReference:
    """A matching booking's reference and the public fields that help tell bookings apart."""

    reference: str
    pickup_date: date
    status: str


def normalise_phone(value: str) -> str:
    """Reduce a NZ phone number to national digits: "+64 21-555 0101" -> "0215550101".

    Bookings keep the phone exactly as typed, so both sides are normalised before comparing.
    """
    digits = re.sub(r"\D", "", value)
    if digits.startswith("64"):
        digits = "0" + digits[2:]
    return digits


def normalise_name(value: str) -> str:
    """Ignore letter case and repeated spaces: "  aroha   SMITH " -> "aroha smith"."""
    return " ".join(value.split()).casefold()


def find_references(
    db: Session, donor_name: str, contact_number: str, pickup_date: date
) -> list[RecoveredReference]:
    """Return every booking on that date whose name and phone both match.

    Usually one booking; more than one only if the donor booked twice for the same day.
    """
    wanted_phone = normalise_phone(contact_number)
    wanted_name = normalise_name(donor_name)
    if not wanted_phone or not wanted_name:
        raise ReferenceNotFoundError(NO_MATCH_MESSAGE)

    # Filter by date in SQL (indexed), then compare the free-text fields in Python because
    # the stored phone keeps the donor's own spacing and +64 / 0 prefix.
    candidates = db.scalars(
        select(Booking).where(Booking.pickup_date == pickup_date).order_by(Booking.id)
    ).all()
    matches = [
        RecoveredReference(
            reference=booking.reference,
            pickup_date=booking.pickup_date,
            status=booking.status.value,
        )
        for booking in candidates
        if normalise_phone(booking.contact_number) == wanted_phone
        and normalise_name(booking.donor_name) == wanted_name
    ]
    if not matches:
        raise ReferenceNotFoundError(NO_MATCH_MESSAGE)
    return matches
