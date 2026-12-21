"""Teacher credential and signed-session helpers."""

import base64
import binascii
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import secrets
import time


SESSION_COOKIE_NAME = "teacher_session"
SESSION_TTL_SECONDS = 8 * 60 * 60
PASSWORD_ITERATIONS = 600_000
TEACHERS_FILE = Path(
    os.environ.get("TEACHERS_FILE", Path(__file__).with_name("teachers.json"))
)

_app_env = os.environ.get("APP_ENV", "development")
_session_secret = os.environ.get("SESSION_SECRET")
if _app_env == "production" and not _session_secret:
    raise RuntimeError("SESSION_SECRET must be configured in production")
if not _session_secret:
    _session_secret = secrets.token_urlsafe(32)
    logging.warning("SESSION_SECRET is unset; teacher sessions reset on restart")
_SESSION_SECRET_BYTES = _session_secret.encode("utf-8")
_DUMMY_SALT = b"teacher-login-timing-salt"


def create_password_record(username: str, password: str) -> dict[str, str]:
    salt = secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return {
        "username": username,
        "salt": salt.hex(),
        "password_hash": password_hash.hex(),
    }


def _read_teacher_records() -> list[dict[str, str]]:
    data = json.loads(TEACHERS_FILE.read_text(encoding="utf-8"))
    records = data.get("teachers") if isinstance(data, dict) else None
    if not isinstance(records, list):
        raise ValueError("Teacher account file must contain a 'teachers' list")

    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Teacher account entries must be objects")
        username = record.get("username")
        salt = record.get("salt")
        password_hash = record.get("password_hash")
        if not all(
            isinstance(value, str) and value
            for value in (username, salt, password_hash)
        ):
            raise ValueError(
                "Teacher account entries require username, salt, and password_hash"
            )
        try:
            bytes.fromhex(salt)
            bytes.fromhex(password_hash)
        except ValueError as error:
            raise ValueError(
                "Teacher account salts and hashes must be hexadecimal"
            ) from error
    return records


def verify_teacher_credentials(username: str, password: str) -> bool:
    records = _read_teacher_records()
    teacher = next(
        (record for record in records if record["username"] == username), None
    )
    if teacher is None:
        hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), _DUMMY_SALT, PASSWORD_ITERATIONS
        )
        return False

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(teacher["salt"]),
        PASSWORD_ITERATIONS,
    ).hex()
    return hmac.compare_digest(password_hash, teacher["password_hash"])


def _encode_urlsafe(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def create_session(username: str) -> str:
    payload = _encode_urlsafe(
        json.dumps(
            {"sub": username, "exp": int(time.time()) + SESSION_TTL_SECONDS},
            separators=(",", ":"),
        ).encode("utf-8")
    )
    signature = hmac.new(
        _SESSION_SECRET_BYTES, payload.encode("ascii"), hashlib.sha256
    ).digest()
    return f"{payload}.{_encode_urlsafe(signature)}"


def get_session_username(token: str | None) -> str | None:
    if not token:
        return None

    try:
        payload, signature = token.split(".", 1)
        expected_signature = _encode_urlsafe(
            hmac.new(
                _SESSION_SECRET_BYTES, payload.encode("ascii"), hashlib.sha256
            ).digest()
        )
        if not hmac.compare_digest(signature, expected_signature):
            return None

        payload_bytes = base64.urlsafe_b64decode(
            payload + "=" * (-len(payload) % 4)
        )
        session = json.loads(payload_bytes)
    except (binascii.Error, UnicodeDecodeError, ValueError):
        return None

    username = session.get("sub") if isinstance(session, dict) else None
    expires_at = session.get("exp") if isinstance(session, dict) else None
    if (
        not isinstance(username, str)
        or not username
        or not isinstance(expires_at, int)
        or expires_at <= time.time()
    ):
        return None
    return username
