import pytest
from unittest.mock import patch, AsyncMock

from app.core.exceptions import AuthenticationError


class TestDeps:
    @pytest.mark.asyncio
    async def test_get_current_user_dep_missing_header(self):
        from app.api.deps import get_current_user_dep
        with pytest.raises(AuthenticationError) as exc_info:
            await get_current_user_dep(authorization=None)
        assert exc_info.value.status_code == 401

    @pytest.mark.asyncio
    async def test_get_current_user_dep_valid(self):
        from app.api.deps import get_current_user_dep
        with patch("app.api.deps.get_current_user") as mock_gu:
            mock_gu.return_value = 42
            user_id = await get_current_user_dep(authorization="Bearer valid-token")
            assert user_id == 42
