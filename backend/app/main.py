from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.db.dependencies import get_db
from app.routers.transactions import router as transactions_router
from app.routers.dashboard import router as dashboard_router
from app.routers.categories import router as categories_router
from app.core.auth import get_current_user
from app.routers.auth import router as auth_router


app = FastAPI()
app.include_router(transactions_router)
app.include_router(dashboard_router)
app.include_router(categories_router)
app.include_router(auth_router)

@app.get("/")
def first_api():
    return {
        "message": "Hello, FastApi!"
    }

@app.get("/health/db")
def check_db(db: Session=Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"database":"connected"}

@app.get("/test-auth")
def test_auth(current_user: dict = Depends(get_current_user)):
    return {
        "message": "Auth successful",
        "user": current_user
    }
    
