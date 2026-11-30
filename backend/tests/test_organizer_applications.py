import asyncio
import logging

from sqlalchemy import select

from app.core.db import SessionLocal
from app.models import OrganizerApplication, OutboxEvent, User, UserRole
from app.services.email_templates import organizer_rejected_email
from app.workers.outbox import process_outbox_once

ADMIN_LIST = "/admin/organizer-applications"


def application_body(**overrides):
    body = {
        "full_name": "Asha Verma",
        "phone": "+91 98765 43210",
        "organization_name": "Lakeside Live",
        "city": "Pune",
        "website": "https://instagram.com/lakesidelive",
        "about": "We run monthly jazz nights for about 200 people at a lakeside venue.",
    }
    return body | overrides


async def apply(client, user, **overrides):
    return await client.post("/organizer-applications", json=application_body(**overrides), headers=user.headers)


async def outbox_types():
    async with SessionLocal() as db:
        return list((await db.scalars(select(OutboxEvent.event_type).order_by(OutboxEvent.id))).all())


async def test_user_applies_and_sees_pending_status(client, make_user):
    alice = await make_user()
    assert (await client.get("/organizer-applications/me", headers=alice.headers)).json() is None

    r = await apply(client, alice)
    assert r.status_code == 201
    assert r.json()["status"] == "pending" and r.json()["user_id"] == alice.id

    mine = (await client.get("/organizer-applications/me", headers=alice.headers)).json()
    assert mine["id"] == r.json()["id"] and mine["organization_name"] == "Lakeside Live"


async def test_application_details_are_validated(client, make_user):
    alice = await make_user()
    assert (await client.post("/organizer-applications", json=application_body())).status_code == 401
    assert (await apply(client, alice, phone="call me")).status_code == 422
    assert (await apply(client, alice, about="too short")).status_code == 422
    assert (await apply(client, alice, website="not a url")).status_code == 422
    assert (await apply(client, alice, website="")).status_code == 201   # website is optional


async def test_only_one_pending_application_at_a_time(client, make_user):
    alice = await make_user()
    assert (await apply(client, alice)).status_code == 201
    assert (await apply(client, alice)).status_code == 409


async def test_concurrent_applications_create_only_one(client, make_user):
    alice = await make_user()
    results = await asyncio.gather(*(apply(client, alice) for _ in range(5)))
    assert sorted(r.status_code for r in results) == [201, 409, 409, 409, 409]


async def test_organizers_and_admins_cannot_apply(client, make_user):
    for role in (UserRole.ORGANIZER, UserRole.ADMIN):
        assert (await apply(client, await make_user(role))).status_code == 409


async def test_only_admins_can_review(client, make_user):
    alice, organizer = await make_user(), await make_user(UserRole.ORGANIZER)
    app_id = (await apply(client, alice)).json()["id"]

    for outsider in (alice, organizer):
        assert (await client.get(ADMIN_LIST, headers=outsider.headers)).status_code == 403
        assert (await client.post(f"{ADMIN_LIST}/{app_id}/approve", headers=outsider.headers)).status_code == 403


async def test_admin_lists_applications_by_status_with_applicant(client, make_user):
    admin, alice, bob = await make_user(UserRole.ADMIN), await make_user(), await make_user()
    a = (await apply(client, alice)).json()["id"]
    b = (await apply(client, bob, organization_name="Bob Beats")).json()["id"]
    await client.post(f"{ADMIN_LIST}/{b}/approve", headers=admin.headers)

    pending = (await client.get(ADMIN_LIST, headers=admin.headers)).json()
    approved = (await client.get(f"{ADMIN_LIST}?status=approved", headers=admin.headers)).json()
    assert [x["id"] for x in pending] == [a]
    assert pending[0]["email"] == alice.email and pending[0]["phone"] == "+91 98765 43210"
    assert [x["id"] for x in approved] == [b]


async def test_approval_makes_the_user_an_organizer(client, make_user, fetch):
    admin, alice = await make_user(UserRole.ADMIN), await make_user()
    app_id = (await apply(client, alice)).json()["id"]

    r = await client.post(f"{ADMIN_LIST}/{app_id}/approve", headers=admin.headers)
    assert r.status_code == 200 and r.json()["status"] == "approved"
    assert (await fetch(User, alice.id)).role == UserRole.ORGANIZER
    assert (await fetch(OrganizerApplication, app_id)).reviewed_by_id == admin.id
    assert await outbox_types() == ["organizer.approved"]

    # the new organizer can create events straight away with the same token
    event = {"name": "Jazz Night", "starts_at": "2030-01-10T13:30:00Z",
             "sale_opens_at": "2030-01-01T00:00:00Z", "ticket_price": "499"}
    assert (await client.post("/events", json=event, headers=alice.headers)).status_code == 201


async def test_rejection_keeps_role_and_allows_reapplying(client, make_user, fetch):
    admin, alice = await make_user(UserRole.ADMIN), await make_user()
    app_id = (await apply(client, alice)).json()["id"]

    assert (await client.post(f"{ADMIN_LIST}/{app_id}/reject", json={"reason": "x"},
                              headers=admin.headers)).status_code == 422   # reason too short
    r = await client.post(f"{ADMIN_LIST}/{app_id}/reject", json={"reason": "Please add a website link"},
                          headers=admin.headers)
    assert r.status_code == 200 and r.json()["review_note"] == "Please add a website link"
    assert (await fetch(User, alice.id)).role == UserRole.USER
    assert await outbox_types() == ["organizer.rejected"]

    mine = (await client.get("/organizer-applications/me", headers=alice.headers)).json()
    assert mine["status"] == "rejected" and mine["review_note"] == "Please add a website link"
    assert (await apply(client, alice)).status_code == 201


async def test_an_application_is_reviewed_only_once(client, make_user):
    admin, alice = await make_user(UserRole.ADMIN), await make_user()
    app_id = (await apply(client, alice)).json()["id"]

    assert (await client.post(f"{ADMIN_LIST}/{app_id}/approve", headers=admin.headers)).status_code == 200
    assert (await client.post(f"{ADMIN_LIST}/{app_id}/approve", headers=admin.headers)).status_code == 409
    assert (await client.post(f"{ADMIN_LIST}/{app_id}/reject", json={"reason": "changed my mind"},
                              headers=admin.headers)).status_code == 409
    assert (await client.post(f"{ADMIN_LIST}/999999/approve", headers=admin.headers)).status_code == 404


async def test_two_admins_reviewing_at_once_only_one_wins(client, make_user):
    admin1, admin2, alice = await make_user(UserRole.ADMIN), await make_user(UserRole.ADMIN), await make_user()
    app_id = (await apply(client, alice)).json()["id"]

    results = await asyncio.gather(
        client.post(f"{ADMIN_LIST}/{app_id}/approve", headers=admin1.headers),
        client.post(f"{ADMIN_LIST}/{app_id}/reject", json={"reason": "Not enough details"}, headers=admin2.headers),
    )
    assert sorted(r.status_code for r in results) == [200, 409]
    assert len(await outbox_types()) == 1


async def test_decision_emails_are_sent_by_the_outbox(client, make_user, caplog):
    caplog.set_level(logging.INFO, logger="seatlock")
    admin, alice, bob = await make_user(UserRole.ADMIN), await make_user(), await make_user()
    a = (await apply(client, alice)).json()["id"]
    b = (await apply(client, bob)).json()["id"]
    await client.post(f"{ADMIN_LIST}/{a}/approve", headers=admin.headers)
    await client.post(f"{ADMIN_LIST}/{b}/reject", json={"reason": "Add your venue"}, headers=admin.headers)

    async with SessionLocal() as db:
        assert await process_outbox_once(db) == 2
    assert f"EMAIL to {alice.email}: organizer.approved" in caplog.text
    assert f"EMAIL to {bob.email}: organizer.rejected" in caplog.text


def test_rejection_email_escapes_the_admins_reason():
    mail = organizer_rejected_email(
        to="a@b.com", username="alice", organization_name="<b>Org</b>",
        reason="<script>x</script>", apply_url="http://localhost:5173/organizer",
    )
    assert "<script>" not in mail.html and "&lt;script&gt;" in mail.html
    assert "<b>Org</b>" not in mail.html
    assert "Feedback from our team: <script>x</script>" in mail.text
