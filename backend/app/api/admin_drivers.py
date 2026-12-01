"""Admin-only driver account management (list, add, reset password, deactivate)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import require_admin
from app.database import get_db
from app.schemas.drivers import DriverCreate, DriverOut, DriverPasswordReset
from app.services.driver_account_service import (
    DriverNotFoundError,
    DriverOnActiveRouteError,
    DuplicateEmailError,
    create_driver,
    deactivate_driver,
    list_drivers,
    reactivate_driver,
    reset_driver_password,
)

router = APIRouter(
    prefix="/api/admin/drivers",
    tags=["admin-drivers"],
    dependencies=[Depends(require_admin)],
)


def _translate_error(error: Exception) -> HTTPException:
    """Map driver-account errors to HTTP responses (same pattern as vehicles)."""
    if isinstance(error, DriverNotFoundError):
        return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error))
    if isinstance(error, (DuplicateEmailError, DriverOnActiveRouteError)):
        return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error))
    return HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(error))


_HANDLED = (ValueError, DriverNotFoundError, DriverOnActiveRouteError)


@router.get("", response_model=list[DriverOut])
def read_drivers(db: Annotated[Session, Depends(get_db)]) -> list[DriverOut]:
    """List active and inactive driver accounts."""
    return [DriverOut.model_validate(driver) for driver in list_drivers(db)]


@router.post("", response_model=DriverOut, status_code=status.HTTP_201_CREATED)
def add_driver(payload: DriverCreate, db: Annotated[Session, Depends(get_db)]) -> DriverOut:
    """Create an active driver who can log in straight away."""
    try:
        driver = create_driver(db, payload.full_name, payload.email, payload.password)
    except _HANDLED as error:
        raise _translate_error(error) from error
    return DriverOut.model_validate(driver)


@router.put("/{driver_id}/password", response_model=DriverOut)
def change_driver_password(
    driver_id: int,
    payload: DriverPasswordReset,
    db: Annotated[Session, Depends(get_db)],
) -> DriverOut:
    """Set a new password for a driver who forgot theirs."""
    try:
        driver = reset_driver_password(db, driver_id, payload.password)
    except _HANDLED as error:
        raise _translate_error(error) from error
    return DriverOut.model_validate(driver)


@router.patch("/{driver_id}/deactivate", response_model=DriverOut)
def deactivate_admin_driver(
    driver_id: int, db: Annotated[Session, Depends(get_db)]
) -> DriverOut:
    """Block the driver's login without deleting the account or its route history."""
    try:
        driver = deactivate_driver(db, driver_id)
    except _HANDLED as error:
        raise _translate_error(error) from error
    return DriverOut.model_validate(driver)


@router.patch("/{driver_id}/reactivate", response_model=DriverOut)
def reactivate_admin_driver(
    driver_id: int, db: Annotated[Session, Depends(get_db)]
) -> DriverOut:
    """Allow an inactive driver to log in and be chosen for routes again."""
    try:
        driver = reactivate_driver(db, driver_id)
    except _HANDLED as error:
        raise _translate_error(error) from error
    return DriverOut.model_validate(driver)
