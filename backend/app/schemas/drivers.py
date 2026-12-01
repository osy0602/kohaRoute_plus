"""Admin driver-account request and response shapes."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class DriverCreate(BaseModel):
    """Fields needed to add a driver login. Detailed checks live in the service."""

    full_name: str = Field(min_length=1, max_length=120)
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=200)


class DriverPasswordReset(BaseModel):
    """A new password chosen by the Admin."""

    password: str = Field(min_length=1, max_length=200)


class DriverOut(BaseModel):
    """Driver fields visible to Admins. The password hash is never returned."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    email: str
    is_active: bool
    created_at: datetime
