from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
from fastapi.concurrency import run_in_threadpool
from pwdlib import PasswordHash
from pwdlib.hashers.argon2 import Argon2Hasher
from pwdlib.hashers.bcrypt import BcryptHasher

from app.core.config import settings

password_hash = PasswordHash(
    (
        Argon2Hasher(),
        BcryptHasher(),
    )
)


ALGORITHM = "HS256"


def create_access_token(subject: str | Any, expires_delta: timedelta) -> str:
    expire = datetime.now(UTC) + expires_delta
    to_encode = {"exp": expire, "sub": str(subject)}
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def verify_password(
    plain_password: str, hashed_password: str
) -> tuple[bool, str | None]:
    return password_hash.verify_and_update(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    return password_hash.hash(password)


# Password hashing is CPU-bound (argon2/bcrypt), so in async code it is run
# in a worker thread to avoid blocking the event loop.
async def averify_password(
    plain_password: str, hashed_password: str
) -> tuple[bool, str | None]:
    return await run_in_threadpool(verify_password, plain_password, hashed_password)


async def aget_password_hash(password: str) -> str:
    return await run_in_threadpool(get_password_hash, password)
