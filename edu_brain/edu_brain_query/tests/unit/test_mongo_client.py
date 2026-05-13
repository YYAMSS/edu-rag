import pytest
from app.db.mongo_session import get_mongo_db


class TestMongoSession:
    def test_get_mongo_db_returns_db(self):
        db = get_mongo_db()
        assert db is not None

    def test_get_mongo_db_repeatable(self):
        db1 = get_mongo_db()
        db2 = get_mongo_db()
        assert db1 is not None
        assert db2 is not None
