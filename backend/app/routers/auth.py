from fastapi import APIRouter, Depends, HTTPException, status, Response, Cookie
from sqlalchemy import text
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from datetime import datetime, timedelta, timezone

from app.db.dependencies import get_db
from app.core.config import settings
from app.schemas.auth import UserRegister, UserLogin
from app.core.security import hash_password, verify_password, hash_refresh_token, generate_refresh_token
from app.core.jwt import create_access_token
from app.core.auth import get_current_user
from app.core.refresh_token import store_refresh_token

router = APIRouter(prefix="/api/v1/auth", tags=["Authenticaton"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register_user(user: UserRegister, db: Session = Depends(get_db)):
    password_hash = hash_password(user.password)

    try:
        result = db.execute(
            text("""
                SELECT * FROM register_user(
                :name,:email,:password_hash)

        """),{
            "name": user.name,
            "email": user.email,
            "password_hash": password_hash
        }
        )

        new_user = result.mappings().first()
        db.commit()
        return {
            "message": "User registered successfully",
            "user": dict(new_user)
        }
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email already registered")


@router.post("/login")
def login_user(user: UserLogin, response: Response, db: Session = Depends(get_db)):
    
        result = db.execute(
            text("""
                SELECT * FROM get_user_by_email(:email)
        """),{"email":user.email}
        )
        db_user = result.mappings().first()
        if not db_user:
             raise HTTPException(
                  status_code=401,
                  detail="Invalid email or password"
             )
        if not verify_password(user.password, db_user["password_hash"]):
             raise HTTPException(status_code=401,detail="Invalid email or password")
        try:
             
          access_token = create_access_token(db_user["id"])
          refresh_token = store_refresh_token(db_user["id"], db)
          db.commit()
        except SQLAlchemyError:
             db.rollback()
             raise
     
        response.set_cookie(
             key="refresh_token",
             value=refresh_token,
             httponly=True,
             secure=False,
             samesite="lax",
             max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS*24*60*60,
             path="/"
             )

        
        return {
             "access_token": access_token,
             "token_type": "bearer"
        }

@router.post("/refresh")
def refresh_access_token(response: Response, db: Session = Depends(get_db), refresh_token: str | None = Cookie(default=None)):
     
     current_time = datetime.now(timezone.utc)
     if refresh_token is None:
          raise HTTPException(status_code=401, detail="Refresh token missing")
     token_hash = hash_refresh_token(refresh_token)
     result = db.execute(text("SELECT id, user_id, expires_at, revoked_at FROM user_refresh_tokens WHERE token_hash = :token_hash"),{
    "token_hash":token_hash})
     db_token = result.mappings().first()
     if db_token is None:
          raise HTTPException(status_code=401, detail="Invalid or expired token")
     if db_token["revoked_at"] is not None:
          raise HTTPException(status_code=401, detail="Invalid or expired token")
     if db_token["expires_at"] <= current_time:
          raise HTTPException(status_code=401, detail="Invalid or expired token")
     try:
          result = db.execute(text("""UPDATE user_refresh_tokens SET revoked_at = CURRENT_TIMESTAMP WHERE id = :token_id AND revoked_at IS NULL AND expires_at > CURRENT_TIMESTAMP RETURNING user_id"""),{"token_id":db_token["id"]})
          db_user = result.mappings().first()
          if db_user is None:
               raise HTTPException(status_code=401, detail="Invalid or expired token")
          new_access_token = create_access_token(db_user["user_id"])
          new_refresh_token = store_refresh_token(db_user["user_id"], db)
          db.commit()
     except SQLAlchemyError:
               db.rollback()
               raise
     response.set_cookie(
                    key="refresh_token",
                    value=new_refresh_token,
                    httponly=True,
                    secure=False,
                    samesite="lax",
                    max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS*24*60*60,
                    path="/"
                    )
     return {
                    "access_token": new_access_token,
                    "token_type": "bearer"
               }

@router.post("/logout")
def logout_user(response: Response, db: Session = Depends(get_db), refresh_token: str | None = Cookie(default=None)):
     
     if refresh_token is None:
          response.delete_cookie(key="refresh_token", path="/")
          return {"message": "logout successful"}
     token_hash = hash_refresh_token(refresh_token)
    
     try:
          result = db.execute(text("""UPDATE user_refresh_tokens SET revoked_at = CURRENT_TIMESTAMP WHERE token_hash = :token_hash AND revoked_at IS NULL AND expires_at > CURRENT_TIMESTAMP RETURNING user_id"""),{"token_hash":token_hash})
          db_user = result.mappings().first()
          if db_user is None:
               response.delete_cookie(key="refresh_token", path="/")
               return {
                    "message":"Logout successful"
               }
          db.commit()
     except SQLAlchemyError:
          db.rollback()
          raise
     response.delete_cookie(key="refresh_token", path="/", httponly=True, secure=False, samesite="lax")
     return {"message": "logout successful"}

 
     
@router.get("/me")
def get_profile(user: dict = Depends(get_current_user), db: Session = Depends(get_db)):
     result = db.execute(
          text("SELECT * FROM get_user_profile(:user_id)"),{"user_id":user["sub"]})
     db_user = result.mappings().first()
     if not db_user:
          raise HTTPException(status_code=404,detail="user not found")
     return dict(db_user)
     



        


    