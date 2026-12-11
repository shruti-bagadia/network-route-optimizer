"""API tests for GET /routes/history."""

import re
from datetime import datetime

import pytest

from app.models import RouteQuery


def test_empty_history_returns_empty_list(client):
    response = client.get("/routes/history")

    assert response.status_code == 200
    assert response.json() == []


def test_route_query_appears_in_history(client):
    for name in ("ServerA", "ServerB"):
        client.post("/nodes", json={"name": name})
    client.post("/edges", json={"source": "ServerA", "destination": "ServerB", "latency": 12.5})
    client.post("/routes/shortest", json={"source": "ServerA", "destination": "ServerB"})

    response = client.get("/routes/history")

    assert response.status_code == 200
    [entry] = response.json()
    created_at = entry.pop("created_at")
    assert entry == {
        "id": 1,
        "source": "ServerA",
        "destination": "ServerB",
        "total_latency": 12.5,
        "path": ["ServerA", "ServerB"],
    }
    assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ", created_at)


def record(db_session, created_at, source="ServerA", destination="ServerB"):
    """Insert a history row with a fixed timestamp (naive UTC, as stored)."""
    query = RouteQuery(
        source=source,
        destination=destination,
        total_latency=1.0,
        path=[source, destination],
        created_at=datetime.fromisoformat(created_at),
    )
    db_session.add(query)
    db_session.commit()
    return query.id


def history_ids(client, **params):
    response = client.get("/routes/history", params=params)
    assert response.status_code == 200, response.json()
    return [entry["id"] for entry in response.json()]


def test_history_is_newest_first(client, db_session):
    middle = record(db_session, "2026-02-20T12:00:00")
    oldest = record(db_session, "2026-02-20T11:00:00")
    newest = record(db_session, "2026-02-20T13:00:00")

    assert history_ids(client) == [newest, middle, oldest]


def test_same_timestamp_is_ordered_by_newest_id(client, db_session):
    first = record(db_session, "2026-02-20T12:00:00")
    second = record(db_session, "2026-02-20T12:00:00")

    assert history_ids(client) == [second, first]


@pytest.fixture
def mixed_history(db_session):
    return {
        "a_to_b": record(db_session, "2026-02-20T10:00:00", "ServerA", "ServerB"),
        "a_to_c": record(db_session, "2026-02-20T11:00:00", "ServerA", "ServerC"),
        "b_to_c": record(db_session, "2026-02-20T12:00:00", "ServerB", "ServerC"),
    }


def expect(mixed_history, *keys):
    return [mixed_history[key] for key in keys]


def test_filter_by_source(client, mixed_history):
    assert history_ids(client, source="ServerA") == expect(mixed_history, "a_to_c", "a_to_b")


def test_filter_by_destination(client, mixed_history):
    assert history_ids(client, destination="ServerC") == expect(mixed_history, "b_to_c", "a_to_c")


def test_filter_by_source_and_destination(client, mixed_history):
    params = {"source": "ServerA", "destination": "ServerC"}

    assert history_ids(client, **params) == expect(mixed_history, "a_to_c")


def test_filter_values_are_trimmed_and_case_sensitive(client, mixed_history):
    assert history_ids(client, source=" ServerB ") == expect(mixed_history, "b_to_c")
    assert history_ids(client, source="serverb") == []


def test_filter_with_unknown_name_returns_empty_list(client, mixed_history):
    assert history_ids(client, source="Ghost") == []


def test_limit_returns_newest_records(client, mixed_history):
    assert history_ids(client, limit=2) == expect(mixed_history, "b_to_c", "a_to_c")


def test_default_limit_is_100(client, db_session):
    for minute in range(101):
        record(db_session, f"2026-02-20T10:{minute // 60:02d}:{minute % 60:02d}")

    assert len(history_ids(client)) == 100


def test_limit_of_1000_is_allowed(client, mixed_history):
    assert len(history_ids(client, limit=1000)) == 3


@pytest.mark.parametrize("limit", ["0", "-1", "1001", "abc", "2.5"])
def test_invalid_limit_returns_400(client, limit):
    response = client.get("/routes/history", params={"limit": limit})

    assert response.status_code == 400
    assert response.json()["error"].startswith("limit:")


@pytest.mark.parametrize("field", ["source", "destination"])
def test_blank_name_filter_returns_400(client, field):
    response = client.get("/routes/history", params={field: "  "})

    assert response.status_code == 400
    assert response.json()["error"].startswith(f"{field}:")


ELEVEN_UTC = "2026-02-20T11:00:00Z"


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        pytest.param({"date_from": ELEVEN_UTC}, ["b_to_c", "a_to_c"], id="from is inclusive"),
        pytest.param({"date_to": ELEVEN_UTC}, ["a_to_c", "a_to_b"], id="to is inclusive"),
        pytest.param(
            {"date_from": ELEVEN_UTC, "date_to": ELEVEN_UTC}, ["a_to_c"], id="equal bounds"
        ),
        pytest.param(
            {"date_from": "2026-02-20T16:30:00+05:30"},
            ["b_to_c", "a_to_c"],
            id="offset converted to UTC",
        ),
        pytest.param(
            {"date_from": "2026-02-20T11:00:00"}, ["b_to_c", "a_to_c"], id="no zone means UTC"
        ),
        pytest.param({"date_from": "2026-02-21T00:00:00Z"}, [], id="nothing in range"),
    ],
)
def test_filter_by_date_range(client, mixed_history, params, expected):
    assert history_ids(client, **params) == expect(mixed_history, *expected)


def test_date_filter_combines_with_other_filters(client, mixed_history):
    params = {"source": "ServerA", "date_from": "2026-02-20T10:30:00Z"}

    assert history_ids(client, **params) == expect(mixed_history, "a_to_c")


@pytest.mark.parametrize("field", ["date_from", "date_to"])
@pytest.mark.parametrize("value", ["yesterday", "2026-13-01T00:00:00Z", "2026-02-30"])
def test_invalid_date_returns_400(client, field, value):
    response = client.get("/routes/history", params={field: value})

    assert response.status_code == 400
    assert response.json()["error"].startswith(f"{field}:")


@pytest.mark.parametrize("field", ["date_from", "date_to"])
@pytest.mark.parametrize(
    "value",
    [
        pytest.param("9999-12-31T23:00:00-05:00", id="after the latest date in UTC"),
        pytest.param("0001-01-01T00:00:00+05:00", id="before the earliest date in UTC"),
    ],
)
def test_date_out_of_range_after_utc_conversion_returns_400(client, field, value):
    response = client.get("/routes/history", params={field: value})

    assert response.status_code == 400
    assert response.json() == {"error": f"{field}: Date is out of range"}


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        pytest.param({"date_to": "2026-02-20"}, ["b_to_c", "a_to_c", "a_to_b"], id="date_to"),
        pytest.param({"date_to": "2026-02-19"}, [], id="date_to the day before"),
        pytest.param({"date_from": "2026-02-20"}, ["b_to_c", "a_to_c", "a_to_b"], id="date_from"),
        pytest.param({"date_from": "2026-02-21"}, [], id="date_from the day after"),
        pytest.param(
            {"date_from": "2026-02-20", "date_to": "2026-02-20"},
            ["b_to_c", "a_to_c", "a_to_b"],
            id="same day for both bounds",
        ),
    ],
)
def test_date_only_bounds_cover_the_whole_day(client, mixed_history, params, expected):
    assert history_ids(client, **params) == expect(mixed_history, *expected)


def test_date_only_date_to_includes_last_second_of_the_day(client, db_session):
    last_second = record(db_session, "2026-02-20T23:59:59")
    record(db_session, "2026-02-21T00:00:00")

    assert history_ids(client, date_to="2026-02-20") == [last_second]


def test_date_from_after_date_to_returns_400(client):
    params = {"date_from": "2026-02-21T00:00:00Z", "date_to": "2026-02-20T00:00:00Z"}

    response = client.get("/routes/history", params=params)

    assert response.status_code == 400
    assert response.json() == {"error": "date_from must not be later than date_to"}


def test_displayed_created_at_can_be_used_as_inclusive_bound(client):
    for name in ("ServerA", "ServerB"):
        client.post("/nodes", json={"name": name})
    client.post("/edges", json={"source": "ServerA", "destination": "ServerB", "latency": 1})
    client.post("/routes/shortest", json={"source": "ServerA", "destination": "ServerB"})
    [entry] = client.get("/routes/history").json()

    exact = {"date_from": entry["created_at"], "date_to": entry["created_at"]}

    assert history_ids(client, **exact) == [entry["id"]]
