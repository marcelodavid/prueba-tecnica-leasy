from datetime import timedelta

import pytest
from django.utils import timezone

from reservations.constants import (
    RESERVATION_STATUS_CANCELLED,
    RESERVATION_STATUS_CONFIRMED,
    RESERVATION_STATUS_ON_HOLD,
    RESERVATION_STATUS_REQUESTED,
)
from reservations.exceptions import (
    ReservationAlreadyStartedError,
    ReservationReasonRequiredError,
    ReservationStatusTransitionError,
)
from reservations.services import ReservationLifecycleService
from reservations.tests.factories import ReservationFactory


@pytest.mark.django_db
def test_confirm_reservation_moves_requested_to_confirmed():
    reservation = ReservationFactory(status="requested")

    ReservationLifecycleService().confirm_reservation(reservation_id=reservation.id)

    reservation.refresh_from_db()
    assert reservation.status == RESERVATION_STATUS_CONFIRMED


@pytest.mark.django_db
def test_confirm_reservation_rejects_invalid_transition():
    reservation = ReservationFactory(status=RESERVATION_STATUS_CANCELLED)

    with pytest.raises(ReservationStatusTransitionError):
        ReservationLifecycleService().confirm_reservation(reservation_id=reservation.id)


@pytest.mark.django_db
@pytest.mark.parametrize(
    "status", [RESERVATION_STATUS_REQUESTED, RESERVATION_STATUS_CONFIRMED]
)
def test_hold_reservation_moves_to_on_hold_with_reason(status):
    reservation = ReservationFactory(status=status)

    ReservationLifecycleService().hold_reservation(
        reservation_id=reservation.id, reason="  Pago pendiente  "
    )

    reservation.refresh_from_db()
    assert reservation.status == RESERVATION_STATUS_ON_HOLD
    assert reservation.hold_reason == "Pago pendiente"


@pytest.mark.django_db
@pytest.mark.parametrize(
    "status", [RESERVATION_STATUS_ON_HOLD, RESERVATION_STATUS_CANCELLED]
)
def test_hold_reservation_rejects_invalid_transition(status):
    reservation = ReservationFactory(status=status)

    with pytest.raises(ReservationStatusTransitionError):
        ReservationLifecycleService().hold_reservation(
            reservation_id=reservation.id, reason="Pago pendiente"
        )


@pytest.mark.django_db
def test_hold_reservation_rejects_started_reservation():
    reservation = ReservationFactory(starts_at=timezone.now() - timedelta(minutes=1))

    with pytest.raises(ReservationAlreadyStartedError):
        ReservationLifecycleService().hold_reservation(
            reservation_id=reservation.id, reason="Pago pendiente"
        )


@pytest.mark.django_db
@pytest.mark.parametrize("reason", ["", "   "])
def test_hold_reservation_requires_reason(reason):
    reservation = ReservationFactory()

    with pytest.raises(ReservationReasonRequiredError):
        ReservationLifecycleService().hold_reservation(
            reservation_id=reservation.id, reason=reason
        )

    reservation.refresh_from_db()
    assert reservation.status == RESERVATION_STATUS_REQUESTED
