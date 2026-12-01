"""Security utilities: password hashing, JWT tokens, and uploaded file validation."""

import io
import re
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Tuple

import bcrypt
import jwt
from fastapi import HTTPException, status

from app.core.config import get_settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
ALLOWED_ACCESS_LEVELS = {"public", "confidential"}
SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9._ -]+")


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify plaintext password against stored bcrypt hash."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except Exception:
        return False


def create_access_token(subject: str, role: str = "admin") -> Tuple[str, int]:
    """Generate a signed HS256 JWT token and return (token, expires_in_seconds)."""
    settings = get_settings()
    expires_delta = timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    now = datetime.now(timezone.utc)
    expire = now + expires_delta
    payload = {
        "sub": subject,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> dict:
    """Validate and decode a JWT token, raising HTTP 401 on invalid/expired tokens."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        if not payload.get("sub"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token payload.",
            )
        return payload
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired. Please sign in again.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials.",
        ) from exc


def sanitize_filename(filename: str) -> str:
    """Strip path traversal components and unsafe characters from an uploaded filename."""
    base = Path(filename or "document.txt").name.strip()
    cleaned = SAFE_FILENAME_RE.sub("_", base).strip(". ")
    if not cleaned:
        cleaned = "uploaded_document.txt"
    return cleaned[:180]


def validate_uploaded_file(filename: str, content: bytes, max_bytes: int | None = None) -> Tuple[str, str]:
    """Validate extension, file size, and binary signature (magic bytes) of an uploaded file.

    Returns (sanitized_filename, normalized_file_type).
    Raises ValueError with an explanatory message if validation fails.
    """
    settings = get_settings()
    limit = max_bytes if max_bytes is not None else settings.max_upload_bytes
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file format '{ext or 'unknown'}'. Only PDF, DOCX, and TXT files are allowed."
        )

    if not content:
        raise ValueError("Uploaded file is empty.")

    if len(content) > limit:
        max_mb = round(limit / (1024 * 1024), 2)
        raise ValueError(f"File exceeds maximum allowed size of {max_mb} MB.")

    if ext == ".pdf":
        if not content.lstrip()[:5].startswith(b"%PDF-"):
            raise ValueError("Invalid PDF file signature. The file does not appear to be a valid PDF.")
        return safe_name, "pdf"

    if ext == ".docx":
        if not content.startswith((b"PK\x03\x04", b"PK\x05\x06")):
            raise ValueError("Invalid DOCX archive signature. The file is not a valid Word document.")
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as zf:
                if "word/document.xml" not in zf.namelist():
                    raise ValueError("Malformed DOCX file: missing word/document.xml.")
        except zipfile.BadZipFile as exc:
            raise ValueError("Corrupted DOCX file cannot be read.") from exc
        return safe_name, "docx"

    # Plain text validation
    if b"\x00" in content[:4096]:
        raise ValueError("Invalid TXT file: binary content detected.")
    try:
        content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            content.decode("latin-1")
        except UnicodeDecodeError as exc:
            raise ValueError("TXT file encoding is not supported. Please save as UTF-8.") from exc
    return safe_name, "txt"
