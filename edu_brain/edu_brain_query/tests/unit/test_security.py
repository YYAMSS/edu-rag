import pytest
from app.config import settings


class TestDevBypassAuth:
    def test_dev_bypass_enabled(self):
        assert settings.DEV_BYPASS_AUTH is True

    def test_jwt_config(self):
        from app.auth.service import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
        assert SECRET_KEY == "edu-rag-jwt-secret-dev"
        assert ALGORITHM == "HS256"
        assert ACCESS_TOKEN_EXPIRE_MINUTES == 30
