"""Admin management of driver login accounts.

Before this, driver accounts could only be created by ``python -m app.seed``. Admins can now
add drivers, reset a forgotten password, and deactivate or reactivate an account. Accounts are
never deleted because saved routes keep pointing at their driver.
"""

import re

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.models import BookingStatus, Route, User, UserRole
from app.security import MAX_PASSWORD_BYTES, hash_password

# Same minimum as the seed passwords (app.seed.MIN_SEED_PASSWORD_LENGTH).
MIN_DRIVER_PASSWORD_LENGTH = 10

# A deliberately simple check: something@something.something with no spaces.
_EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

_FINISHED_STOP_STATUSES = frozenset({BookingStatus.COMPLETED, BookingStatus.MISSED})


class DriverNotFoundError(LookupError):
    """Raised when the id does not belong to a driver account."""


class DuplicateEmailError(ValueError):
    """Raised when any staff account (Admin or driver) already uses the email."""


class DriverOnActiveRouteError(RuntimeError):
    """Raised when a driver still has stops that are not Completed or Missed."""


def normalise_email(value: str) -> str:
    """Trim and lower-case an email, and reject an obviously invalid one."""
    email = value.strip().lower()
    if not _EMAIL.fullmatch(email) or len(email) > 254:
        raise ValueError("Enter a valid email address.")
    return email


def normalise_full_name(value: str) -> str:
    """Collapse repeated spaces and require a name."""
    name = " ".join(value.split())
    if not name:
        raise ValueError("Driver name is required.")
    if len(name) > 120:
        raise ValueError("Driver name must be at most 120 characters.")
    return name


def validate_password(password: str) -> None:
    """Require 10+ characters and stay inside bcrypt's 72-byte limit."""
    if len(password) < MIN_DRIVER_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must be at least {MIN_DRIVER_PASSWORD_LENGTH} characters."
        )
    if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_BYTES} bytes.")


def list_drivers(db: Session) -> list[User]:
    """Return driver accounts, active first, then by name."""
    statement = (
        select(User)
        .where(User.role == UserRole.DRIVER)
        .order_by(User.is_active.desc(), User.full_name, User.email)
    )
    return list(db.scalars(statement).all())


def get_driver(db: Session, driver_id: int) -> User:
    """Return one driver account; Admin accounts are treated as not found."""
    user = db.get(User, driver_id)
    if user is None or user.role != UserRole.DRIVER:
        raise DriverNotFoundError("Driver not found")
    return user


def _ensure_email_available(db: Session, email: str) -> None:
    """Check all staff accounts so a driver cannot take an Admin's email."""
    if db.scalar(select(User.id).where(func.lower(User.email) == email)) is not None:
        raise DuplicateEmailError("That email is already used by another staff account.")


def create_driver(db: Session, full_name: str, email: str, password: str) -> User:
    """Create an active driver account with a bcrypt-hashed password."""
    name = normalise_full_name(full_name)
    normalised_email = normalise_email(email)
    validate_password(password)
    _ensure_email_available(db, normalised_email)
    driver = User(
        full_name=name,
        email=normalised_email,
        password_hash=hash_password(password),
        role=UserRole.DRIVER,
        is_active=True,
    )
    db.add(driver)
    try:
        db.commit()
    except IntegrityError as error:
        db.rollback()
        raise DuplicateEmailError(
            "That email is already used by another staff account."
        ) from error
    db.refresh(driver)
    return driver


def reset_driver_password(db: Session, driver_id: int, password: str) -> User:
    """Replace a driver's password, for example when they forgot it."""
    driver = get_driver(db, driver_id)
    validate_password(password)
    driver.password_hash = hash_password(password)
    db.commit()
    db.refresh(driver)
    return driver


def deactivate_driver(db: Session, driver_id: int) -> User:
    """Stop a driver logging in, unless they still have unfinished route stops.

    Same rule as vehicles: a route blocks deactivation until every stop on it is Completed or
    Missed. A deactivated driver's existing logins stop working on the next request because
    ``get_current_user`` reloads the account each time.
    """
    driver = get_driver(db, driver_id)
    routes = db.scalars(
        select(Route).where(Route.driver_id == driver_id).options(selectinload(Route.stops))
    ).all()
    for route in routes:
        stop_statuses = [stop.status for stop in route.stops]
        if not stop_statuses or not all(
            status in _FINISHED_STOP_STATUSES for status in stop_statuses
        ):
            raise DriverOnActiveRouteError(
                "This driver is on a Planned or In progress route."
            )
    if driver.is_active:
        driver.is_active = False
        db.commit()
        db.refresh(driver)
    return driver


def reactivate_driver(db: Session, driver_id: int) -> User:
    """Let an inactive driver log in and be chosen for routes again."""
    driver = get_driver(db, driver_id)
    if not driver.is_active:
        driver.is_active = True
        db.commit()
        db.refresh(driver)
    return driver
