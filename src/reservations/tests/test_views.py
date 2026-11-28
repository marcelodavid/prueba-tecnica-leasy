import pytest
from django.urls import reverse

from reservations.constants import (
    RESERVATION_STATUS_CANCELLED,
    RESERVATION_STATUS_ON_HOLD,
    RESERVATION_STATUS_REQUESTED,
)
from reservations.tests.factories import ReservationFactory, UserFactory, grant_permission


@pytest.mark.django_db
def test_reservation_list_requires_login(client):
    response = client.get(reverse("reservation_list"))
    assert response.status_code == 302


@pytest.mark.django_db
def test_reservation_list_renders_for_user_with_permission(client):
    reservation = ReservationFactory()
    user = UserFactory()
    grant_permission(user=user, codename="view_reservation")
    client.force_login(user)

    response = client.get(reverse("reservation_list"))

    assert response.status_code == 200
    assert reservation.customer.display_name in response.content.decode()


@pytest.mark.django_db
def test_reservation_confirm_requires_permission(client):
    reservation = ReservationFactory()
    user = UserFactory()
    client.force_login(user)

    response = client.post(reverse("reservation_confirm", args=[reservation.id]))

    assert response.status_code == 403


@pytest.mark.django_db
def test_reservation_hold_requires_hold_permission(client):
    reservation = ReservationFactory()
    user = UserFactory()
    grant_permission(user=user, codename="change_reservation")
    client.force_login(user)

    response = client.post(
        reverse("reservation_hold", args=[reservation.id]),
        data={"reason": "Pago pendiente"},
    )

    assert response.status_code == 403
    reservation.refresh_from_db()
    assert reservation.status == RESERVATION_STATUS_REQUESTED


@pytest.mark.django_db
def test_reservation_hold_shows_reason_in_detail_and_status_in_list(client):
    reservation = ReservationFactory()
    user = UserFactory()
    grant_permission(user=user, codename="view_reservation")
    grant_permission(user=user, codename="hold_reservation")
    client.force_login(user)

    response = client.post(
        reverse("reservation_hold", args=[reservation.id]),
        data={"reason": "Pago pendiente"},
        follow=True,
    )

    assert response.status_code == 200
    assert "Pago pendiente" in response.content.decode()
    reservation.refresh_from_db()
    assert reservation.status == RESERVATION_STATUS_ON_HOLD

    list_response = client.get(reverse("reservation_list"))
    assert "On Hold" in list_response.content.decode()


@pytest.mark.django_db
@pytest.mark.parametrize(
    ("reason", "expected_message"),
    [("   ", "obligatorio"), ("x" * 501, "500 caracteres")],
)
def test_reservation_hold_with_invalid_reason_keeps_reservation_unchanged(
    client, reason, expected_message
):
    reservation = ReservationFactory()
    user = UserFactory()
    grant_permission(user=user, codename="view_reservation")
    grant_permission(user=user, codename="hold_reservation")
    client.force_login(user)

    response = client.post(
        reverse("reservation_hold", args=[reservation.id]),
        data={"reason": reason},
        follow=True,
    )

    assert expected_message in response.content.decode()
    reservation.refresh_from_db()
    assert reservation.status == RESERVATION_STATUS_REQUESTED
    assert reservation.hold_reason == ""


@pytest.mark.django_db
def test_reservation_hold_shows_domain_error_in_spanish(client):
    reservation = ReservationFactory(status=RESERVATION_STATUS_CANCELLED)
    user = UserFactory()
    grant_permission(user=user, codename="view_reservation")
    grant_permission(user=user, codename="hold_reservation")
    client.force_login(user)

    response = client.post(
        reverse("reservation_hold", args=[reservation.id]),
        data={"reason": "Pago pendiente"},
        follow=True,
    )

    assert "Solo las reservas solicitadas o confirmadas" in response.content.decode()
    reservation.refresh_from_db()
    assert reservation.status == RESERVATION_STATUS_CANCELLED


@pytest.mark.django_db
def test_reservation_confirm_invalid_transition_shows_message(client):
    reservation = ReservationFactory(status=RESERVATION_STATUS_ON_HOLD)
    user = UserFactory()
    grant_permission(user=user, codename="view_reservation")
    grant_permission(user=user, codename="change_reservation")
    client.force_login(user)

    response = client.post(
        reverse("reservation_confirm", args=[reservation.id]),
        follow=True,
    )

    assert response.status_code == 200
    assert "Solo las reservas solicitadas pueden confirmarse." in response.content.decode()
    reservation.refresh_from_db()
    assert reservation.status == RESERVATION_STATUS_ON_HOLD
