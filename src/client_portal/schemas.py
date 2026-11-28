from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from reservations.constants import RESERVATION_REASON_MAX_LENGTH
from reservations.models import Reservation


class ProblemDetailSchema(BaseModel):
    type: str
    title: str
    status: int
    detail: str
    code: str
    instance: str
    errors: list[dict] | None = None

    @classmethod
    def make(
        cls,
        *,
        request,
        status: int,
        code: str,
        title: str,
        detail: str,
        errors: list[dict] | None = None,
    ) -> "ProblemDetailSchema":
        return cls(
            type=f"urn:assessment:problem:{code}",
            title=title,
            status=status,
            detail=detail,
            code=code,
            instance=request.path,
            errors=errors,
        )


class LoginRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=4, max_length=255)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ClientProfileSchema(BaseModel):
    id: UUID
    email: str
    display_name: str


class ReservationListItem(BaseModel):
    id: UUID
    room_name: str
    status: str
    starts_at: datetime
    ends_at: datetime
    cancel_reason: str | None = None

    @classmethod
    def from_reservation(cls, reservation: Reservation) -> "ReservationListItem":
        return cls(
            id=reservation.id,
            room_name=reservation.room.name,
            status=reservation.status,
            starts_at=reservation.starts_at,
            ends_at=reservation.ends_at,
            cancel_reason=reservation.cancel_reason or None,
        )


class CancelReservationRequest(BaseModel):
    # Optional at schema level so missing, null and blank reasons all reach the
    # domain rule and return the same `reservation_reason_required` problem.
    reason: str | None = Field(None, max_length=RESERVATION_REASON_MAX_LENGTH)
