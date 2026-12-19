
import hashlib

from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.dependencies import get_db


def get_current_user(
    session_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db)
):
    # 1. Check whether the browser sent a session cookie
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required"
        )

    # 2. Hash the token received from the browser
    token_hash = hashlib.sha256(
        session_token.encode()
    ).hexdigest()

    # 3. Find a valid, active session
    result = db.execute(
        text("""
            SELECT
                u.id,
                u.name,
                u.email
            FROM user_sessions s
            JOIN users u ON u.id = s.user_id
            WHERE s.session_token_hash = :token_hash
              AND s.revoked_at IS NULL
              AND s.expires_at > CURRENT_TIMESTAMP
        """),
        {"token_hash": token_hash}
    )

    current_user = result.mappings().first()

    # 4. Reject invalid, revoked, or expired sessions
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired session"
        )

    # 5. Return authenticated user's details
    return dict(current_user)
