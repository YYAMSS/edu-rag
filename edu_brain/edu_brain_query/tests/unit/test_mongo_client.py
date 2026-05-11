"""
Unit tests for MongoClient — chat history CRUD operations with mocked Motor.
"""

import pytest
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.fixture
def mock_motor_client():
    """Mock AsyncIOMotorClient and its collection chain."""
    collection = MagicMock(name="collection")

    # insert_one
    ins_result = MagicMock()
    ins_result.inserted_id = "abc123"
    collection.insert_one = AsyncMock(return_value=ins_result)

    # find_one
    collection.find_one = AsyncMock()

    # find -> cursor
    cursor = MagicMock(name="cursor")
    cursor.to_list = AsyncMock(return_value=[])
    collection.find = MagicMock(return_value=cursor)

    # update_one
    upd_result = MagicMock()
    upd_result.modified_count = 1
    collection.update_one = AsyncMock(return_value=upd_result)

    # delete_one
    del_result = MagicMock()
    del_result.deleted_count = 1
    collection.delete_one = AsyncMock(return_value=del_result)

    # create_index
    collection.create_index = AsyncMock()

    # database
    db = MagicMock(name="db")
    db.__getitem__.return_value = collection

    # client
    client = MagicMock(name="motor_client")
    client.__getitem__.return_value = db

    with patch(
        "app.clients.mongo_client.AsyncIOMotorClient",
        return_value=client,
    ):
        yield collection


@pytest.fixture
def client(mock_motor_client):
    """Create a MongoClient with mocked Motor."""
    from app.clients.mongo_client import MongoClient

    c = MongoClient()
    return c


class TestInsertChatHistory:
    @pytest.mark.asyncio
    async def test_insert_returns_id(self, client, mock_motor_client):
        hist = {
            "user_id": 1,
            "session_id": "sess-001",
            "messages": [{"role": "user", "content": "hello"}],
        }
        result = await client.insert_chat_history(hist)
        assert result == "abc123"
        mock_motor_client.insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_insert_adds_default_timestamps(self, client, mock_motor_client):
        hist = {
            "user_id": 1,
            "session_id": "sess-002",
            "messages": [],
        }
        await client.insert_chat_history(hist)

        call_args = mock_motor_client.insert_one.call_args[0][0]
        assert "created_at" in call_args
        assert "updated_at" in call_args
        assert "ttl" in call_args
        assert isinstance(call_args["created_at"], datetime)
        assert isinstance(call_args["ttl"], datetime)


class TestFindHistoryBySession:
    @pytest.mark.asyncio
    async def test_find_returns_document(self, client, mock_motor_client):
        expected = {
            "user_id": 1,
            "session_id": "sess-001",
            "messages": [{"role": "user", "content": "hello"}],
        }
        mock_motor_client.find_one.return_value = expected

        result = await client.find_history_by_session("sess-001")
        assert result == expected
        mock_motor_client.find_one.assert_called_once_with(
            {"session_id": "sess-001"}
        )

    @pytest.mark.asyncio
    async def test_find_returns_none_when_missing(self, client, mock_motor_client):
        mock_motor_client.find_one.return_value = None

        result = await client.find_history_by_session("nonexistent")
        assert result is None


class TestFindSessionsByUser:
    @pytest.mark.asyncio
    async def test_find_sessions_paginated(self, client, mock_motor_client):
        mock_docs = [
            {"session_id": "s1", "user_id": 42},
            {"session_id": "s2", "user_id": 42},
        ]

        # We need to mock the cursor chain properly
        find_chain = MagicMock()
        find_chain.sort.return_value = find_chain
        find_chain.skip.return_value = find_chain
        find_chain.limit.return_value = find_chain
        find_chain.to_list = AsyncMock(return_value=mock_docs)
        mock_motor_client.find.return_value = find_chain

        results = await client.find_sessions_by_user(42, page=1, page_size=10)
        assert len(results) == 2
        assert results[0]["session_id"] == "s1"
        # Verify pagination
        find_chain.skip.assert_called_once_with(0)
        find_chain.limit.assert_called_once_with(10)

    @pytest.mark.asyncio
    async def test_find_sessions_page_2_skip(self, client, mock_motor_client):
        find_chain = MagicMock()
        find_chain.sort.return_value = find_chain
        find_chain.skip.return_value = find_chain
        find_chain.limit.return_value = find_chain
        find_chain.to_list = AsyncMock(return_value=[])
        mock_motor_client.find.return_value = find_chain

        await client.find_sessions_by_user(42, page=3, page_size=5)
        find_chain.skip.assert_called_once_with(10)  # (3-1)*5


class TestUpdateHistory:
    @pytest.mark.asyncio
    async def test_update_replaces_messages(self, client, mock_motor_client):
        new_messages = [{"role": "assistant", "content": "response"}]
        result = await client.update_history("sess-001", new_messages)
        assert result == 1

        call_args = mock_motor_client.update_one.call_args
        assert call_args[0][0] == {"session_id": "sess-001"}
        assert "$set" in call_args[0][1]
        assert call_args[0][1]["$set"]["messages"] == new_messages

    @pytest.mark.asyncio
    async def test_update_sets_updated_at(self, client, mock_motor_client):
        result = await client.update_history("sess-001", [])
        call_args = mock_motor_client.update_one.call_args
        assert "updated_at" in call_args[0][1]["$set"]


class TestDeleteHistory:
    @pytest.mark.asyncio
    async def test_delete_returns_count(self, client, mock_motor_client):
        result = await client.delete_history("sess-001")
        assert result == 1
        mock_motor_client.delete_one.assert_called_once_with(
            {"session_id": "sess-001"}
        )

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_zero(self, client, mock_motor_client):
        mock_motor_client.delete_one.return_value.deleted_count = 0
        result = await client.delete_history("nonexistent")
        assert result == 0


class TestCreateTtlIndex:
    @pytest.mark.asyncio
    async def test_creates_ttl_index(self, client, mock_motor_client):
        await client.create_ttl_index()
        mock_motor_client.create_index.assert_called_once_with(
            "ttl", expireAfterSeconds=0
        )
