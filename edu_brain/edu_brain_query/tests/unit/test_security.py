import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from app.core.security import verify_token, get_current_user
from app.core.exceptions import AuthenticationError


class TestVerifyToken:
    """Tests for verify_token function."""

    @pytest.fixture
    def mock_httpx_client(self):
        """Fixture that returns a mock AsyncClient class."""
        with patch("app.core.security.httpx.AsyncClient") as mock_client_cls:
            mock_client = AsyncMock()
            mock_client_cls.return_value.__aenter__.return_value = mock_client
            yield mock_client

    @pytest.mark.asyncio
    async def test_verify_token_valid(self, mock_httpx_client):
        """Test verify_token returns decoded token dict for a valid token."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"user_id": 42, "username": "test_user"}
        mock_httpx_client.post.return_value = mock_response

        result = await verify_token("valid-token")

        assert result == {"user_id": 42, "username": "test_user"}
        mock_httpx_client.post.assert_called_once()

    @pytest.mark.asyncio
    async def test_verify_token_invalid_status(self, mock_httpx_client):
        """Test verify_token raises AuthenticationError on non-200 status."""
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_httpx_client.post.return_value = mock_response

        with pytest.raises(AuthenticationError) as exc_info:
            await verify_token("invalid-token")

        assert "Token 验证失败" in exc_info.value.detail
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_verify_token_missing_user_id(self, mock_httpx_client):
        """Test verify_token raises AuthenticationError when user_id is missing."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"username": "test_user"}
        mock_httpx_client.post.return_value = mock_response

        with pytest.raises(AuthenticationError) as exc_info:
            await verify_token("token-without-uid")

        assert "缺少 user_id" in exc_info.value.detail
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_verify_token_timeout(self, mock_httpx_client):
        """Test verify_token raises AuthenticationError on timeout."""
        import httpx
        mock_httpx_client.post.side_effect = httpx.TimeoutException("timeout")

        with pytest.raises(AuthenticationError) as exc_info:
            await verify_token("token-timeout")

        assert "超时" in exc_info.value.detail
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_verify_token_request_error(self, mock_httpx_client):
        """Test verify_token raises AuthenticationError on connection error."""
        import httpx
        mock_httpx_client.post.side_effect = httpx.RequestError("connection refused")

        with pytest.raises(AuthenticationError) as exc_info:
            await verify_token("token-conn-err")

        assert "无法连接" in exc_info.value.detail
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_verify_token_unexpected_error(self, mock_httpx_client):
        """Test verify_token wraps unexpected exceptions."""
        mock_httpx_client.post.side_effect = RuntimeError("unexpected boom")

        with pytest.raises(AuthenticationError) as exc_info:
            await verify_token("token-unexpected")

        assert "异常" in exc_info.value.detail


class TestGetCurrentUser:
    """Tests for get_current_user function."""

    @pytest.fixture
    def mock_verify_token(self):
        """Fixture to mock verify_token."""
        with patch("app.core.security.verify_token") as mock_verify:
            yield mock_verify

    @pytest.mark.asyncio
    async def test_get_current_user_valid(self, mock_verify_token):
        """Test get_current_user extracts and returns user_id from a valid Bearer token."""
        mock_verify_token.return_value = {"user_id": 7}

        user_id = await get_current_user("Bearer valid-token-here")

        assert user_id == 7
        mock_verify_token.assert_called_once_with("valid-token-here")

    @pytest.mark.asyncio
    async def test_get_current_user_int_user_id(self, mock_verify_token):
        """Test get_current_user returns int even when user_id is a string."""
        mock_verify_token.return_value = {"user_id": "99"}

        user_id = await get_current_user("Bearer token-str-uid")

        assert user_id == 99
        assert isinstance(user_id, int)

    @pytest.mark.asyncio
    async def test_get_current_user_missing_header(self):
        """Test get_current_user raises AuthenticationError when header is None."""
        with pytest.raises(AuthenticationError) as exc_info:
            await get_current_user(None)

        assert "缺少 Authorization" in exc_info.value.detail
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_empty_header(self):
        """Test get_current_user raises AuthenticationError when header is empty."""
        with pytest.raises(AuthenticationError) as exc_info:
            await get_current_user("")

        assert "缺少 Authorization" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_get_current_user_wrong_scheme(self):
        """Test get_current_user raises when scheme is not Bearer."""
        with pytest.raises(AuthenticationError) as exc_info:
            await get_current_user("Basic YWxhZGRpbjpvcGVuc2VzYW1l")

        assert "格式错误" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_get_current_user_empty_token(self):
        """Test get_current_user raises when Bearer token is empty."""
        with pytest.raises(AuthenticationError) as exc_info:
            await get_current_user("Bearer ")

        assert "为空" in exc_info.value.detail

    @pytest.mark.asyncio
    async def test_get_current_user_trim_token(self, mock_verify_token):
        """Test get_current_user strips whitespace from the token."""
        mock_verify_token.return_value = {"user_id": 1}

        user_id = await get_current_user("Bearer   padded-token  ")

        assert user_id == 1
        mock_verify_token.assert_called_once_with("padded-token")
