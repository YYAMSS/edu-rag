from datetime import datetime, timedelta, timezone
import bcrypt
from jose import jwt, JWTError
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.auth.models import User

SECRET_KEY = "edu-rag-jwt-secret-dev"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
REFRESH_TOKEN_EXPIRE_DAYS = 7


class AuthService:
    @staticmethod
    def hash_password(password: str) -> str:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")

    @staticmethod
    def verify_password(plain: str, hashed: str) -> bool:
        return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))

    @staticmethod
    def create_access_token(data: dict) -> str:
        to_encode = data.copy()
        to_encode["exp"] = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        return jwt.encode(to_encode, SECRET_KEY, ALGORITHM)

    @staticmethod
    def create_refresh_token(data: dict) -> str:
        to_encode = data.copy()
        to_encode["exp"] = datetime.now(timezone.utc) + timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS)
        to_encode["type"] = "refresh"
        return jwt.encode(to_encode, SECRET_KEY, ALGORITHM)

    @staticmethod
    def decode_token(token: str) -> dict | None:
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        except JWTError:
            return None

    @staticmethod
    async def register(db: AsyncSession, req) -> dict:
        result = await db.execute(select(User).where(User.username == req.username))
        if result.scalar_one_or_none():
            raise ValueError("Username already exists")

        user = User(
            username=req.username,
            email=req.email,
            hashed_password=AuthService.hash_password(req.password),
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return {"user_id": user.id, "username": user.username, "message": "Registration successful"}

    @staticmethod
    async def login(db: AsyncSession, req) -> dict:
        result = await db.execute(select(User).where(User.username == req.username))
        user = result.scalar_one_or_none()
        if not user or not AuthService.verify_password(req.password, user.hashed_password):
            raise ValueError("Invalid username or password")

        access_token = AuthService.create_access_token({
            "sub": str(user.id), "username": user.username,
            "email": user.email, "role": user.role.value,
        })
        refresh_token = AuthService.create_refresh_token({"sub": str(user.id)})
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": {
                "id": user.id, "username": user.username,
                "email": user.email, "role": user.role.value,
                "is_active": user.is_active,
            },
        }

    @staticmethod
    async def refresh(refresh_token: str) -> dict:
        payload = AuthService.decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise ValueError("Invalid refresh token")
        access_token = AuthService.create_access_token({
            "sub": payload["sub"], "username": "", "email": "", "role": "",
        })
        return {"access_token": access_token, "token_type": "bearer"}

    @staticmethod
    async def get_current_user(db: AsyncSession, token: str):
        payload = AuthService.decode_token(token)
        if not payload:
            return None
        result = await db.execute(select(User).where(User.id == int(payload["sub"])))
        return result.scalar_one_or_none()
