from pwdlib import PasswordHash
import secrets
import hashlib

password_hash = PasswordHash.recommended()

def hash_password(password: str)->str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str)->bool:
    return password_hash.verify(password, hashed_password)

def generate_refresh_token():
    refresh_token = secrets.token_urlsafe(32)
    return refresh_token

def hash_refresh_token(refresh_token: str):
    return hashlib.sha256(refresh_token.encode()).hexdigest()