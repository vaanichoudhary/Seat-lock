from datetime import datetime, timedelta, timezone

from app.models import UserRole


def event_body(**overrides):
    now = datetime.now(timezone.utc)
    body = {
        "name": "Test Show",
        "starts_at": (now + timedelta(days=10)).isoformat(),
        "sale_opens_at": (now + timedelta(days=1)).isoformat(),
        "ticket_price": "499.00",
    }
    return body | overrides


async def create_events(client, make_user):
    org = await make_user(UserRole.ORGANIZER)
    for body in [
        event_body(name="Jazz by the Lake", venue="Lakeview Amphitheatre", city="Bengaluru"),
        event_body(name="Indie Rock Night", description="Three local bands", venue="The Basement", city="Pune"),
        event_body(name="Techno Warehouse", venue="Dock 9", city="Mumbai"),
        event_body(name="Classical Evening", city="Mumbai"),
    ]:
        assert (await client.post("/events", json=body, headers=org.headers)).status_code == 201


# ---------- search & location ----------
async def test_search_matches_name_description_venue_and_city(client, make_user):
    await create_events(client, make_user)

    async def names(q):
        return [e["name"] for e in (await client.get("/events", params={"q": q})).json()]

    assert await names("jazz") == ["Jazz by the Lake"]             # name, any case
    assert await names("local bands") == ["Indie Rock Night"]      # description
    assert await names("dock") == ["Techno Warehouse"]             # venue
    assert await names("mumbai") == ["Techno Warehouse", "Classical Evening"]   # city
    assert await names("opera") == []


async def test_city_filter_ignores_case(client, make_user):
    await create_events(client, make_user)
    r = await client.get("/events", params={"city": "mumbai"})
    assert {e["name"] for e in r.json()} == {"Techno Warehouse", "Classical Evening"}


async def test_search_and_city_combine(client, make_user):
    await create_events(client, make_user)
    r = await client.get("/events", params={"city": "Mumbai", "q": "techno"})
    assert [e["name"] for e in r.json()] == ["Techno Warehouse"]


async def test_cities_lists_each_city_once(client, make_user):
    await create_events(client, make_user)
    assert (await client.get("/events/cities")).json() == ["Bengaluru", "Mumbai", "Pune"]


# ---------- wishlist ----------
async def test_wishlist_needs_login(client, make_event):
    event = await make_event()
    assert (await client.get("/wishlist")).status_code == 401
    assert (await client.put(f"/wishlist/{event.id}")).status_code == 401


async def test_save_list_and_remove(client, make_user, make_event):
    alice = await make_user()
    first, second = await make_event(), await make_event()

    assert (await client.put(f"/wishlist/{first.id}", headers=alice.headers)).status_code == 204
    assert (await client.put(f"/wishlist/{second.id}", headers=alice.headers)).status_code == 204
    saved = (await client.get("/wishlist", headers=alice.headers)).json()
    assert [e["id"] for e in saved] == [second.id, first.id]   # newest saved first

    assert (await client.delete(f"/wishlist/{first.id}", headers=alice.headers)).status_code == 204
    saved = (await client.get("/wishlist", headers=alice.headers)).json()
    assert [e["id"] for e in saved] == [second.id]


async def test_saving_twice_or_removing_twice_is_harmless(client, make_user, make_event):
    alice = await make_user()
    event = await make_event()
    for _ in range(2):
        assert (await client.put(f"/wishlist/{event.id}", headers=alice.headers)).status_code == 204
    assert len((await client.get("/wishlist", headers=alice.headers)).json()) == 1
    for _ in range(2):
        assert (await client.delete(f"/wishlist/{event.id}", headers=alice.headers)).status_code == 204


async def test_each_user_has_their_own_wishlist(client, make_user, make_event):
    alice, bob = await make_user(), await make_user()
    event = await make_event()
    await client.put(f"/wishlist/{event.id}", headers=alice.headers)
    assert (await client.get("/wishlist", headers=bob.headers)).json() == []


async def test_cannot_save_an_event_that_does_not_exist(client, make_user):
    alice = await make_user()
    assert (await client.put("/wishlist/999999", headers=alice.headers)).status_code == 404
