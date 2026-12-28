from fastapi import Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from datetime import timedelta, timezone, datetime
from app.db.dependencies import get_db
from app.core.auth import get_current_user
from app.core.security import generate_refresh_token, hash_refresh_token
from app.core.config import settings

def store_refresh_token(user_id: int, db: Session):
    current_time = datetime.now(timezone.utc)
    refresh_token = generate_refresh_token()
    hashed_refresh_token = hash_refresh_token(refresh_token)
    expiry_at = current_time+timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    try:

        db.execute(
        text("INSERT INTO user_refresh_tokens (user_id, token_hash, expires_at) VALUES (:user_id, :token_hash, :expires_at)"),{
            "user_id": user_id,
            "token_hash": hashed_refresh_token,
            "expires_at": expiry_at
        }
    )
        db.commit()
        
    except SQLAlchemyError:
        db.rollback()
        raise
    return refresh_token

    


