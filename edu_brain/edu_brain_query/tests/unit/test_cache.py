import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.core.cache import CacheManager


class TestCacheManager:
    """Tests for CacheManager class."""

    @pytest.fixture
    def mock_redis(self):
        """Fixture that mocks the aioredis.from_url and returns a mock Redis instance."""
        with patch("app.core.cache.aioredis") as mock_aioredis:
            mock_redis_instance = AsyncMock()
            mock_aioredis.from_url.return_value = mock_redis_instance
            yield mock_redis_instance

    @pytest.fixture
    def cache(self, mock_redis):
        """Fixture that returns a CacheManager with mocked Redis."""
        return CacheManager(redis_url="redis://test:6379/0")

    @pytest.mark.asyncio
    async def test_get_existing_key(self, cache, mock_redis):
        """Test get returns the value for an existing key."""
        mock_redis.get.return_value = "cached_value"

        result = await cache.get("my_key")

        assert result == "cached_value"
        mock_redis.get.assert_called_once_with("my_key")

    @pytest.mark.asyncio
    async def test_get_missing_key(self, cache, mock_redis):
        """Test get returns None for a non-existent key."""
        mock_redis.get.return_value = None

        result = await cache.get("missing_key")

        assert result is None
        mock_redis.get.assert_called_once_with("missing_key")

    @pytest.mark.asyncio
    async def test_get_empty_string(self, cache, mock_redis):
        """Test get handles empty string values."""
        mock_redis.get.return_value = ""

        result = await cache.get("empty_key")

        assert result == ""

    @pytest.mark.asyncio
    async def test_set_with_ttl(self, cache, mock_redis):
        """Test set stores a value with TTL."""
        mock_redis.set.return_value = None

        await cache.set("key1", "value1", 3600)

        mock_redis.set.assert_called_once_with("key1", "value1", ex=3600)

    @pytest.mark.asyncio
    async def test_set_with_zero_ttl(self, cache, mock_redis):
        """Test set with a TTL of zero."""
        mock_redis.set.return_value = None

        await cache.set("key_expire_immediate", "val", 0)

        mock_redis.set.assert_called_once_with("key_expire_immediate", "val", ex=0)

    @pytest.mark.asyncio
    async def test_set_json_value(self, cache, mock_redis):
        """Test set with a JSON string value."""
        mock_redis.set.return_value = None
        json_val = '{"user_id": 1, "session_id": "abc-123"}'

        await cache.set("session:abc-123", json_val, 86400)

        mock_redis.set.assert_called_once_with("session:abc-123", json_val, ex=86400)

    @pytest.mark.asyncio
    async def test_delete_existing_key(self, cache, mock_redis):
        """Test delete removes a key."""
        mock_redis.delete.return_value = 1

        await cache.delete("key_to_delete")

        mock_redis.delete.assert_called_once_with("key_to_delete")

    @pytest.mark.asyncio
    async def test_delete_missing_key(self, cache, mock_redis):
        """Test delete handles non-existent key gracefully."""
        mock_redis.delete.return_value = 0

        await cache.delete("nonexistent_key")

        mock_redis.delete.assert_called_once_with("nonexistent_key")

    @pytest.mark.asyncio
    async def test_lazy_connection_initialization(self, cache, mock_redis):
        """Test that Redis connection is initialized lazily on first operation."""
        # Before any call, _redis should be None
        assert cache._redis is None

        # First call triggers connection
        mock_redis.get.return_value = "hello"
        await cache.get("first_key")

        assert cache._redis is not None

    @pytest.mark.asyncio
    async def test_connection_reused(self, cache, mock_redis):
        """Test that the same Redis connection is reused across calls."""
        mock_redis.get.return_value = "v"

        await cache.get("k1")
        conn1 = cache._redis
        await cache.get("k2")
        conn2 = cache._redis

        assert conn1 is conn2

    @pytest.mark.asyncio
    async def test_close_connection(self, cache, mock_redis):
        """Test close properly closes the Redis connection."""
        mock_redis.get.return_value = "x"
        await cache.get("k")
        assert cache._redis is not None

        await cache.close()

        mock_redis.close.assert_called_once()
        assert cache._redis is None

    @pytest.mark.asyncio
    async def test_close_without_initialized_connection(self, cache, mock_redis):
        """Test close is safe to call when connection was never initialized."""
        assert cache._redis is None

        await cache.close()

        # Should not raise and redis.close should not be called
        mock_redis.close.assert_not_called()

    @pytest.mark.asyncio
    async def test_set_then_get(self, cache, mock_redis):
        """Test set followed by get with the same key."""
        # Mock set and get separately
        mock_redis.set.return_value = None
        mock_redis.get.return_value = "stored_value"

        await cache.set("k", "stored_value", 300)
        result = await cache.get("k")

        assert result == "stored_value"
        mock_redis.set.assert_called_once_with("k", "stored_value", ex=300)
        mock_redis.get.assert_called_once_with("k")

    @pytest.mark.asyncio
    async def test_set_delete_get(self, cache, mock_redis):
        """Test the full lifecycle: set, delete, get returns None."""
        mock_redis.set.return_value = None
        mock_redis.delete.return_value = 1
        mock_redis.get.return_value = None

        await cache.set("lifecycle_key", "temp", 60)
        await cache.delete("lifecycle_key")
        result = await cache.get("lifecycle_key")

        assert result is None

    @pytest.mark.asyncio
    async def test_custom_redis_url(self):
        """Test CacheManager respects a custom Redis URL."""
        with patch("app.core.cache.aioredis") as mock_aioredis:
            mock_instance = AsyncMock()
            mock_aioredis.from_url.return_value = mock_instance
            custom_url = "redis://custom-host:6380/1"

            cm = CacheManager(redis_url=custom_url)
            mock_instance.get.return_value = "data"

            await cm.get("test")

            mock_aioredis.from_url.assert_called_once_with(
                custom_url, decode_responses=True
            )

    @pytest.mark.asyncio
    async def test_default_redis_url_from_settings(self):
        """Test CacheManager uses settings.REDIS_URL by default."""
        with patch("app.core.cache.aioredis") as mock_aioredis:
            mock_instance = AsyncMock()
            mock_aioredis.from_url.return_value = mock_instance
            mock_instance.get.return_value = "from_settings"

            cm = CacheManager()  # no argument -> uses settings.REDIS_URL
            result = await cm.get("k")

            assert result == "from_settings"
            # from_url was called with the default settings URL
            assert mock_aioredis.from_url.called
