import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime


class TestHistoryService:
    @pytest.fixture
    def mock_collection(self):
        col = MagicMock()
        col.insert_one = AsyncMock(return_value=MagicMock(inserted_id="fake_id"))
        col.find_one = AsyncMock(return_value=None)
        col.find = MagicMock()
        col.count_documents = AsyncMock(return_value=0)
        col.update_one = AsyncMock(return_value=MagicMock(matched_count=1))
        col.delete_one = AsyncMock(return_value=MagicMock(deleted_count=0))
        return col

    @pytest.fixture
    def history_service(self, mock_collection):
        mock_db = AsyncMock()
        mock_db.chat_histories = mock_collection

        with patch("app.services.history_service.get_mongo_db", AsyncMock(return_value=mock_db)):
            from app.services.history_service import HistoryService
            svc = HistoryService()
            yield svc, mock_collection

    @pytest.mark.asyncio
    async def test_save_new_session(self, history_service):
        svc, col = history_service
        col.find_one.return_value = None

        await svc.save("session-1", 1, "Hello", "Hi there!")
        col.insert_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_save_updates_existing(self, history_service):
        svc, col = history_service
        col.find_one.return_value = {
            "session_id": "session-1",
            "messages": [{"role": "user", "content": "Old", "timestamp": datetime.utcnow()}],
        }

        await svc.save("session-1", 1, "New", "Response")
        col.update_one.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_sessions_paginated(self, history_service):
        svc, col = history_service

        async def async_iter(lst):
            for item in lst:
                yield item

        cursor = MagicMock()
        cursor.sort.return_value = cursor
        cursor.skip.return_value = cursor
        cursor.limit.return_value = cursor
        cursor.__aiter__ = MagicMock(return_value=async_iter([]).__aiter__())
        col.find.return_value = cursor
        col.count_documents.return_value = 5

        result = await svc.get_sessions(1, page=1, page_size=10)
        assert result["total"] == 5
        assert isinstance(result["sessions"], list)

    @pytest.mark.asyncio
    async def test_get_session_detail_not_found(self, history_service):
        svc, col = history_service
        col.find_one.return_value = None

        result = await svc.get_session_detail("nonexistent")
        assert result is None

    @pytest.mark.asyncio
    async def test_get_session_detail_found(self, history_service):
        svc, col = history_service
        col.find_one.return_value = {
            "session_id": "s1",
            "messages": [],
            "created_at": datetime.utcnow(),
        }

        result = await svc.get_session_detail("s1")
        assert result is not None
        assert result["session_id"] == "s1"

    @pytest.mark.asyncio
    async def test_delete_session(self, history_service):
        svc, col = history_service
        col.delete_one.return_value.deleted_count = 1

        deleted = await svc.delete_session("s1")
        assert deleted is True

    @pytest.mark.asyncio
    async def test_delete_session_not_found(self, history_service):
        svc, col = history_service
        col.delete_one.return_value.deleted_count = 0

        deleted = await svc.delete_session("s1")
        assert deleted is False
