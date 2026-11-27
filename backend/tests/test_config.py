from app.core.config import normalize_database_url


def test_hosting_provider_urls_are_converted_for_asyncpg():
    neon = "postgresql://u:pw@ep-x.neon.tech/db?sslmode=require&channel_binding=require"
    assert normalize_database_url(neon) == "postgresql+asyncpg://u:pw@ep-x.neon.tech/db?ssl=require"

    heroku_style = "postgres://u:pw@host:5432/db"
    assert normalize_database_url(heroku_style) == "postgresql+asyncpg://u:pw@host:5432/db"


def test_local_url_is_left_alone():
    url = "postgresql+asyncpg://seatlock:pw@localhost:5435/seatlock"
    assert normalize_database_url(url) == url
