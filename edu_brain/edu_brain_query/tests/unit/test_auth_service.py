import pytest
from app.auth.service import AuthService


def test_hash_and_verify_password():
    pw = "test123"
    hashed = AuthService.hash_password(pw)
    assert AuthService.verify_password(pw, hashed) is True
    assert AuthService.verify_password("wrong", hashed) is False


def test_create_and_decode_access_token():
    token = AuthService.create_access_token({"sub": "1", "username": "test", "email": "a@b.com", "role": "student"})
    payload = AuthService.decode_token(token)
    assert payload["sub"] == "1"
    assert payload["username"] == "test"


def test_create_and_decode_refresh_token():
    token = AuthService.create_refresh_token({"sub": "1"})
    payload = AuthService.decode_token(token)
    assert payload["type"] == "refresh"


def test_decode_invalid_token():
    assert AuthService.decode_token("invalid.token.here") is None
