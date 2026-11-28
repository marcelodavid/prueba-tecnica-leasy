import uuid
from datetime import timedelta

import pytest
from django.utils import timezone

from client_portal.security import ClientTokenService
from reservations.constants import (
    RESERVATION_STATUS_CANCELLED,
    RESERVATION_STATUS_ON_HOLD,
    RESERVATION_STATUS_REQUESTED,
)
from reservations.tests.factories import CustomerFactory, ReservationFactory, UserFactory


@pytest.mark.django_db
def test_login_returns_access_token(client):
    user = UserFactory(email="alice@example.com", username="alice", password="demo1234")
    customer = CustomerFactory(user=user)

    response = client.post(
        "/api/v1/auth/login",
        data={"email": customer.user.email, "password": "demo1234"},
        content_type="application/json",
    )

    assert response.status_code == 200
    assert "access_token" in response.json()


@pytest.mark.django_db
def test_me_returns_customer_profile(client):
    customer = CustomerFactory()
    token = ClientTokenService.issue_access_token(customer=customer)

    response = client.get(
        "/api/v1/auth/me",
        HTTP_AUTHORIZATION=f"Bearer {token}",
    )

    assert response.status_code == 200
    assert response.json()["id"] == str(customer.id)


@pytest.mark.django_db
def test_reservation_list_is_scoped_to_customer(client):
    customer = CustomerFactory()
    other_customer = CustomerFactory()
    own_reservation = ReservationFactory(customer=customer)
    ReservationFactory(customer=other_customer)
    token = ClientTokenService.issue_access_token(customer=customer)

    response = client.get(
        "/api/v1/reservations/",
        HTTP_AUTHORIZATION=f"Bearer {token}",
    )

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]["id"] == str(own_reservation.id)


def cancel(client, *, reservation_id, customer=None, payload=None):
    headers = {}
    if customer is not None:
        token = ClientTokenService.issue_access_token(customer=customer)
        headers["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    return client.post(
        f"/api/v1/reservations/{reservation_id}/cancel",
        data=payload if payload is not None else {"reason": "Cambio de planes"},
        content_type="application/json",
        **headers,
    )


@pytest.mark.django_db
def test_cancel_reservation_by_owner_returns_cancelled_item(client):
    reservation = ReservationFactory(status=RESERVATION_STATUS_ON_HOLD)

    response = cancel(
        client,
        reservation_id=reservation.id,
        customer=reservation.customer,
        payload={"reason": "  Cambio de planes  "},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == RESERVATION_STATUS_CANCELLED
    assert payload["cancel_reason"] == "Cambio de planes"
    assert "hold_reason" not in payload


@pytest.mark.django_db
@pytest.mark.parametrize("owned_by_other_customer", [True, False])
def test_cancel_reservation_not_owned_or_missing_returns_not_found(
    client, owned_by_other_customer
):
    customer = CustomerFactory()
    reservation_id = ReservationFactory().id if owned_by_other_customer else uuid.uuid4()

    response = cancel(client, reservation_id=reservation_id, customer=customer)

    assert response.status_code == 404
    assert response.json()["code"] == "reservation_not_found"


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("reservation_kwargs", "expected_code"),
    [
        ({"status": RESERVATION_STATUS_CANCELLED}, "reservation_invalid_transition"),
        (
            {"starts_at": timezone.now() - timedelta(minutes=1)},
            "reservation_already_started",
        ),
    ],
)
def test_cancel_reservation_not_cancellable_returns_conflict(
    client, reservation_kwargs, expected_code
):
    reservation = ReservationFactory(**reservation_kwargs)

    response = cancel(client, reservation_id=reservation.id, customer=reservation.customer)

    assert response.status_code == 409
    assert response.json()["code"] == expected_code


@pytest.mark.django_db
@pytest.mark.parametrize("payload", [{}, {"reason": None}, {"reason": "   "}])
def test_cancel_reservation_requires_reason(client, payload):
    reservation = ReservationFactory()

    response = cancel(
        client, reservation_id=reservation.id, customer=reservation.customer, payload=payload
    )

    assert response.status_code == 400
    assert response.json()["code"] == "reservation_reason_required"
    reservation.refresh_from_db()
    assert reservation.status == RESERVATION_STATUS_REQUESTED


@pytest.mark.django_db
def test_cancel_reservation_requires_authentication(client):
    reservation = ReservationFactory()

    response = cancel(client, reservation_id=reservation.id)

    assert response.status_code == 401


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("reservation_id", "payload"),
    [
        (None, {"reason": 123}),
        (None, {"reason": "x" * 501}),
        ("not-a-uuid", {"reason": "Cambio de planes"}),
    ],
)
def test_cancel_reservation_invalid_request_returns_validation_problem(
    client, reservation_id, payload
):
    reservation = ReservationFactory()

    response = cancel(
        client,
        reservation_id=reservation_id or reservation.id,
        customer=reservation.customer,
        payload=payload,
    )

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "validation_error"
    assert body["errors"]
