import jwt
from datetime import datetime, timedelta, timezone
from app.core.config import settings

def create_access_token(user_id: int):
    current_time = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "iat": current_time,
        "exp": current_time + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    }
    jwt_token = jwt.encode(payload,settings.JWT_SECRET_KEY,settings.JWT_ALGORITHM)
    return jwt_token

def verify_access_token(token: str):
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY,algorithms=[settings.JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None



if __name__=="__main__":
    token = create_access_token(4)
    decoded = verify_access_token(token)
    print(decoded)

