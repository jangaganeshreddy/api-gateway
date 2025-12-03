"""
Auth Service
Handles authentication: login, register, token generation.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import jwt
from datetime import datetime, timedelta
import os

app = FastAPI(title="Auth Service")

# Config
SECRET_KEY = os.getenv("JWT_SECRET", "your-secret-key-change-in-production")
ALGORITHM = "HS256"

# Mock user database
USERS_DB = {
    "user1": {"password": "pass123", "email": "user1@example.com", "scopes": ["products:read", "orders:read"]},
    "user2": {"password": "pass456", "email": "user2@example.com", "scopes": ["products:read", "products:write", "orders:read", "orders:write"]},
    "admin": {"password": "admin123", "email": "admin@example.com", "scopes": ["admin:all"]}
}


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int


def create_token(user_id: str, email: str, scopes: list, expires_in: int = 3600) -> str:
    payload = {
        "sub": user_id,
        "email": email,
        "scopes": scopes,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(seconds=expires_in)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


@app.get("/health")
def health():
    return {"status": "healthy", "service": "auth-service"}


@app.post("/auth/login", response_model=TokenResponse)
def login(request: LoginRequest):
    user = USERS_DB.get(request.username)
    
    if not user or user["password"] != request.password:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    
    token = create_token(
        user_id=request.username,
        email=user["email"],
        scopes=user["scopes"]
    )
    
    return TokenResponse(access_token=token, expires_in=3600)


@app.post("/auth/register")
def register(request: RegisterRequest):
    if request.username in USERS_DB:
        raise HTTPException(status_code=400, detail="User already exists")
    
    USERS_DB[request.username] = {
        "password": request.password,
        "email": request.email,
        "scopes": ["products:read", "orders:read"]
    }
    
    return {"message": "User registered successfully"}


@app.get("/auth/validate")
def validate_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {"valid": True, "payload": payload}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)