import pytest
from unittest.mock import patch, AsyncMock


class TestDeps:
    @pytest.mark.asyncio
    async def test_get_current_user_dep_missing_header_returns_zero(self):
        from app.api.deps import get_current_user_dep

        with patch("app.api.deps.settings") as mock_settings:
            mock_settings.DEV_BYPASS_AUTH = False
            user_id = await get_current_user_dep(
                authorization=None,
                db=AsyncMock(),
            )
            assert user_id == 0

    @pytest.mark.asyncio
    async def test_get_current_user_dep_invalid_header_returns_zero(self):
        from app.api.deps import get_current_user_dep

        with patch("app.api.deps.settings") as mock_settings:
            mock_settings.DEV_BYPASS_AUTH = False
            user_id = await get_current_user_dep(
                authorization="InvalidToken",
                db=AsyncMock(),
            )
            assert user_id == 0

    @pytest.mark.asyncio
    async def test_get_current_user_dep_valid_token(self):
        from app.api.deps import get_current_user_dep
        from app.auth.service import AuthService

        mock_user = AsyncMock()
        mock_user.id = 42

        with patch("app.api.deps.settings") as mock_settings:
            mock_settings.DEV_BYPASS_AUTH = False
            with patch.object(AuthService, "get_current_user", new=AsyncMock(return_value=mock_user)):
                user_id = await get_current_user_dep(
                    authorization="Bearer valid-token",
                    db=AsyncMock(),
                )
                assert user_id == 42

    @pytest.mark.asyncio
    async def test_get_current_user_dep_user_not_found_returns_zero(self):
        from app.api.deps import get_current_user_dep
        from app.auth.service import AuthService

        with patch("app.api.deps.settings") as mock_settings:
            mock_settings.DEV_BYPASS_AUTH = False
            with patch.object(AuthService, "get_current_user", new=AsyncMock(return_value=None)):
                user_id = await get_current_user_dep(
                    authorization="Bearer invalid-token",
                    db=AsyncMock(),
                )
                assert user_id == 0

    @pytest.mark.asyncio
    async def test_get_current_user_dep_dev_bypass(self):
        from app.api.deps import get_current_user_dep

        with patch("app.api.deps.settings") as mock_settings:
            mock_settings.DEV_BYPASS_AUTH = True
            user_id = await get_current_user_dep(
                authorization=None,
                db=AsyncMock(),
            )
            assert user_id == 1
