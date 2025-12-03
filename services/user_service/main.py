"""
User Service
User profile management.
"""

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel

app = FastAPI(title="User Service")

USERS = {
    "user1": {"username": "user1", "email": "user1@example.com", "name": "John Doe"},
    "user2": {"username": "user2", "email": "user2@example.com", "name": "Jane Smith"},
    "admin": {"username": "admin", "email": "admin@example.com", "name": "Admin User"}
}


class UserUpdate(BaseModel):
    email: str = None
    name: str = None


@app.get("/health")
def health():
    return {"status": "healthy", "service": "user-service"}


@app.get("/users/me")
def get_current_user(x_user_id: str = Header(default=None)):
    if not x_user_id or x_user_id not in USERS:
        raise HTTPException(status_code=404, detail="User not found")
    return USERS[x_user_id]


@app.put("/users/me")
def update_user(update: UserUpdate, x_user_id: str = Header(default=None)):
    if not x_user_id or x_user_id not in USERS:
        raise HTTPException(status_code=404, detail="User not found")
    
    if update.email:
        USERS[x_user_id]["email"] = update.email
    if update.name:
        USERS[x_user_id]["name"] = update.name
    
    return USERS[x_user_id]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8005)