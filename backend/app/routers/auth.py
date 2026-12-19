
import secrets
import hashlib
from fastapi import APIRouter, Depends, HTTPException, Response, Cookie
from sqlalchemy.orm import Session
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.db.dependencies import get_db
from app.schemas.auth import UserRegister, UserLogin
from app.core.security import hash_password, verify_password

router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"]
)

@router.post("/register", status_code=201)
def register_user(
    user: UserRegister,
    db: Session = Depends(get_db)
):
    hashed_password = hash_password(user.password)

    try:
        result = db.execute(
            text("""
                SELECT * FROM register_user(
                    :name,
                    :email,
                    :password_hash
                )
            """),
            {
                "name": user.name,
                "email": user.email,
                "password_hash": hashed_password
            }
        )

        new_user = result.mappings().first()

        if not new_user:
            raise HTTPException(
                status_code=400,
                detail="User registration failed"
            )

        db.commit()

        return new_user

    except IntegrityError as e:
        db.rollback()

        if "users_email_key" in str(e.orig):
            raise HTTPException(
                status_code=409,
                detail="Email already registered"
            )

        raise HTTPException(
            status_code=400,
            detail="Invalid database operation"
        )

    except SQLAlchemyError:
            db.rollback()

            raise HTTPException(
                status_code=500,
                detail="Database operation failed"
            )


@router.post("/login")
def login_user(
    user: UserLogin,
    response: Response,
    db: Session = Depends(get_db)
):
    try:
        # 1. Find user by email
        result = db.execute(
            text("""
                SELECT * FROM get_user_by_email(:email)
            """),
            {"email": user.email}
        )

        db_user = result.mappings().first()

        # 2. Verify credentials
        if not db_user or not verify_password(
            user.password,
            db_user["password_hash"]
        ):
            raise HTTPException(
                status_code=401,
                detail="Invalid email or password"
            )

        # 3. Generate a secure session token
        session_token = secrets.token_urlsafe(32)

        # 4. Hash the token before storing it
        token_hash = hashlib.sha256(
            session_token.encode()
        ).hexdigest()

        # 5. Revoke previous active sessions
        db.execute(
            text("""
                UPDATE user_sessions
                SET revoked_at = CURRENT_TIMESTAMP
                WHERE user_id = :user_id
                  AND revoked_at IS NULL
            """),
            {"user_id": db_user["id"]}
        )

        # 6. Create a new session (expires in 7 days)
        db.execute(
            text("""
                INSERT INTO user_sessions (
                    user_id,
                    session_token_hash,
                    expires_at
                )
                VALUES (
                    :user_id,
                    :token_hash,
                    CURRENT_TIMESTAMP + INTERVAL '7 days'
                )
            """),
            {
                "user_id": db_user["id"],
                "token_hash": token_hash
            }
        )

        db.commit()

        # 7. Send the original token in an HttpOnly cookie
        response.set_cookie(
            key="session_token",
            value=session_token,
            httponly=True,
            secure=False,  # Change to True in production with HTTPS
            samesite="lax",
            max_age=7 * 24 * 60 * 60,
            path="/"
        )

        return {
            "message": "Login successful",
            "user": {
                "id": db_user["id"],
                "name": db_user["name"],
                "email": db_user["email"]
            }
        }

    except HTTPException:
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Database operation failed"
        )


@router.post("/logout")
def logout_user(
    response: Response,
    session_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db)
):
    if not session_token:
        raise HTTPException(status_code=401, detail="No active session")
    token_hash = hashlib.sha256(
        session_token.encode()
    ).hexdigest()

    try:
        result = db.execute(
            text("""
            UPDATE user_sessions
            SET revoked_at = CURRENT_TIMESTAMP
            WHERE session_token_hash = :token_hash
            AND revoked_at IS NULL
"""),
{"token_hash": token_hash}
        )
        if result.rowcount == 0:
            raise HTTPException(
                status_code=401,
                detail="Invalid or already revoked session"
            )
        db.commit()
        response.delete_cookie(key="session_token",
                               httponly=True,
                               secure=False,
                               samesite="lax",
                               path="/")
        return {"message":"Logged out successfully"}
    except HTTPException:
        raise
    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Logout failed"
        )