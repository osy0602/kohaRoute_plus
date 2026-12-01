"""Admin driver account management: list, add, reset password, deactivate, reactivate."""

from datetime import date, timedelta

import pytest

from app.models import Booking, BookingStatus, Route, RouteStop, User, UserRole
from app.security import create_access_token, verify_password

GOOD_PASSWORD = "Driver-Pass-2026"


@pytest.fixture(autouse=True)
def fast_bcrypt(monkeypatch):
    """Use the cheapest bcrypt cost so password tests stay quick."""
    monkeypatch.setattr("app.security.BCRYPT_ROUNDS", 4)


def _headers(user_id: int, role: str) -> dict[str, str]:
    token = create_access_token(user_id, role, timedelta(minutes=10))
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def ctx(client, db_session):
    """An Admin, one existing driver, and auth headers for both."""
    admin = User(
        email="admin@koha.nz",
        password_hash="unused",
        full_name="Driver Admin",
        role=UserRole.ADMIN,
        is_active=True,
    )
    driver = User(
        email="existing.driver@koha.nz",
        password_hash="unused",
        full_name="Existing Driver",
        role=UserRole.DRIVER,
        is_active=True,
    )
    db_session.add_all([admin, driver])
    db_session.commit()
    return {
        "client": client,
        "db": db_session,
        "admin_user": admin,
        "driver_user": driver,
        "admin": _headers(admin.id, "admin"),
        "driver": _headers(driver.id, "driver"),
    }


def _new_driver(**overrides) -> dict:
    body = {"full_name": "New Driver", "email": "new.driver@koha.nz", "password": GOOD_PASSWORD}
    body.update(overrides)
    return body


def test_driver_endpoints_require_admin(ctx):
    client = ctx["client"]
    assert client.get("/api/admin/drivers").status_code == 401
    assert client.get("/api/admin/drivers", headers=ctx["driver"]).status_code == 403
    assert (
        client.post("/api/admin/drivers", json=_new_driver(), headers=ctx["driver"]).status_code
        == 403
    )
    driver_id = ctx["driver_user"].id
    assert (
        client.patch(f"/api/admin/drivers/{driver_id}/deactivate", headers=ctx["driver"])
        .status_code
        == 403
    )


def test_list_returns_only_drivers_without_password_hash(ctx):
    response = ctx["client"].get("/api/admin/drivers", headers=ctx["admin"])
    assert response.status_code == 200
    body = response.json()
    assert [item["email"] for item in body] == ["existing.driver@koha.nz"]
    assert set(body[0]) == {"id", "full_name", "email", "is_active", "created_at"}


def test_admin_adds_driver_who_can_log_in(ctx):
    client = ctx["client"]
    response = client.post(
        "/api/admin/drivers",
        json=_new_driver(full_name="  Aroha   Smith ", email="  Aroha@Koha.NZ "),
        headers=ctx["admin"],
    )
    assert response.status_code == 201
    created = response.json()
    assert created["full_name"] == "Aroha Smith"
    assert created["email"] == "aroha@koha.nz"
    assert created["is_active"] is True

    stored = ctx["db"].get(User, created["id"])
    assert stored.role == UserRole.DRIVER
    assert stored.password_hash != GOOD_PASSWORD
    assert verify_password(GOOD_PASSWORD, stored.password_hash)

    login = client.post(
        "/api/auth/login", json={"email": "aroha@koha.nz", "password": GOOD_PASSWORD}
    )
    assert login.status_code == 200
    assert login.json()["user"]["role"] == "driver"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("full_name", "   "),
        ("email", "not-an-email"),
        ("email", "two words@koha.nz"),
        ("password", "short"),
        ("password", "é" * 40),  # 80 bytes, over bcrypt's 72-byte limit
    ],
)
def test_invalid_driver_values_are_rejected(ctx, field, value):
    response = ctx["client"].post(
        "/api/admin/drivers", json=_new_driver(**{field: value}), headers=ctx["admin"]
    )
    assert response.status_code == 422
    assert ctx["db"].query(User).filter(User.role == UserRole.DRIVER).count() == 1


@pytest.mark.parametrize("email", ["EXISTING.driver@koha.nz", "admin@koha.nz"])
def test_duplicate_email_is_rejected_for_any_staff_account(ctx, email):
    response = ctx["client"].post(
        "/api/admin/drivers", json=_new_driver(email=email), headers=ctx["admin"]
    )
    assert response.status_code == 409
    assert "already used" in response.json()["detail"]


def test_reset_password_replaces_old_password(ctx):
    client = ctx["client"]
    created = client.post("/api/admin/drivers", json=_new_driver(), headers=ctx["admin"]).json()
    response = client.put(
        f"/api/admin/drivers/{created['id']}/password",
        json={"password": "Brand-New-Pass-1"},
        headers=ctx["admin"],
    )
    assert response.status_code == 200
    old = client.post(
        "/api/auth/login", json={"email": "new.driver@koha.nz", "password": GOOD_PASSWORD}
    )
    new = client.post(
        "/api/auth/login", json={"email": "new.driver@koha.nz", "password": "Brand-New-Pass-1"}
    )
    assert old.status_code == 401
    assert new.status_code == 200


def test_reset_password_rejects_short_password(ctx):
    response = ctx["client"].put(
        f"/api/admin/drivers/{ctx['driver_user'].id}/password",
        json={"password": "short"},
        headers=ctx["admin"],
    )
    assert response.status_code == 422


def test_admin_accounts_are_not_managed_here(ctx):
    admin_id = ctx["admin_user"].id
    client = ctx["client"]
    assert (
        client.patch(f"/api/admin/drivers/{admin_id}/deactivate", headers=ctx["admin"]).status_code
        == 404
    )
    assert (
        client.put(
            f"/api/admin/drivers/{admin_id}/password",
            json={"password": GOOD_PASSWORD},
            headers=ctx["admin"],
        ).status_code
        == 404
    )
    assert ctx["db"].get(User, admin_id).is_active is True


def test_unknown_driver_returns_404(ctx):
    assert (
        ctx["client"].patch("/api/admin/drivers/9999/reactivate", headers=ctx["admin"]).status_code
        == 404
    )


def test_deactivated_driver_cannot_log_in_or_use_old_token(ctx):
    client = ctx["client"]
    created = client.post("/api/admin/drivers", json=_new_driver(), headers=ctx["admin"]).json()
    token_headers = _headers(created["id"], "driver")

    response = client.patch(f"/api/admin/drivers/{created['id']}/deactivate", headers=ctx["admin"])
    assert response.status_code == 200
    assert response.json()["is_active"] is False
    assert ctx["db"].get(User, created["id"]) is not None  # kept, not deleted

    login = client.post(
        "/api/auth/login", json={"email": "new.driver@koha.nz", "password": GOOD_PASSWORD}
    )
    assert login.status_code == 401
    assert client.get("/api/auth/me", headers=token_headers).status_code == 401

    listed = client.get("/api/admin/drivers", headers=ctx["admin"]).json()
    assert [item["is_active"] for item in listed] == [True, False]  # active first


def test_reactivated_driver_can_log_in_again(ctx):
    client = ctx["client"]
    created = client.post("/api/admin/drivers", json=_new_driver(), headers=ctx["admin"]).json()
    client.patch(f"/api/admin/drivers/{created['id']}/deactivate", headers=ctx["admin"])
    response = client.patch(f"/api/admin/drivers/{created['id']}/reactivate", headers=ctx["admin"])
    assert response.status_code == 200
    assert response.json()["is_active"] is True
    login = client.post(
        "/api/auth/login", json={"email": "new.driver@koha.nz", "password": GOOD_PASSWORD}
    )
    assert login.status_code == 200


def _route_for(db, driver_id: int, stop_status: BookingStatus | None) -> Route:
    """Save a route for the driver, with one stop in the given status (or no stops)."""
    from app.models import Vehicle

    vehicle = Vehicle(
        name="Van", plate_number="DRV001", capacity_kg=600, capacity_litres=3000, is_active=True
    )
    db.add(vehicle)
    db.flush()
    route = Route(
        pickup_date=date.today(),
        driver_id=driver_id,
        vehicle_id=vehicle.id,
        vehicle_name="Van",
        vehicle_plate_number="DRV001",
        vehicle_capacity_kg=600,
        vehicle_capacity_litres=3000,
        geometry="",
        color="#247BA0",
    )
    db.add(route)
    db.flush()
    if stop_status is not None:
        booking = Booking(
            reference="KR-DRV-001",
            donor_name="Donor",
            contact_number="021 555 0001",
            address_text="1 Sample Road, Auckland",
            latitude=-36.8,
            longitude=174.6,
            pickup_date=date.today(),
            size="Medium",
            quantity=1,
            estimated_weight_kg=15,
            estimated_volume_l=60,
            status=stop_status,
        )
        db.add(booking)
        db.flush()
        db.add(RouteStop(route_id=route.id, booking_id=booking.id, sequence=1, status=stop_status))
    db.commit()
    return route


@pytest.mark.parametrize("stop_status", [None, BookingStatus.SCHEDULED])
def test_driver_on_unfinished_route_cannot_be_deactivated(ctx, stop_status):
    driver_id = ctx["driver_user"].id
    _route_for(ctx["db"], driver_id, stop_status)
    response = ctx["client"].patch(
        f"/api/admin/drivers/{driver_id}/deactivate", headers=ctx["admin"]
    )
    assert response.status_code == 409
    assert "Planned or In progress route" in response.json()["detail"]
    assert ctx["db"].get(User, driver_id).is_active is True


@pytest.mark.parametrize("stop_status", [BookingStatus.COMPLETED, BookingStatus.MISSED])
def test_finished_route_does_not_block_deactivation(ctx, stop_status):
    driver_id = ctx["driver_user"].id
    _route_for(ctx["db"], driver_id, stop_status)
    response = ctx["client"].patch(
        f"/api/admin/drivers/{driver_id}/deactivate", headers=ctx["admin"]
    )
    assert response.status_code == 200
    assert response.json()["is_active"] is False
