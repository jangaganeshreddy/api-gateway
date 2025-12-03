"""
Generate Test JWT Tokens
"""

import jwt
import argparse
from datetime import datetime, timedelta

SECRET = "your-secret-key-change-in-production"


def generate_token(user_id: str, scopes: list, expires_in: int = 3600):
    payload = {
        "sub": user_id,
        "email": f"{user_id}@example.com",
        "scopes": scopes,
        "iat": datetime.utcnow(),
        "exp": datetime.utcnow() + timedelta(seconds=expires_in)
    }
    return jwt.encode(payload, SECRET, algorithm="HS256")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--user-id", default="testuser")
    parser.add_argument("--scopes", nargs="+", default=["products:read", "orders:read"])
    parser.add_argument("--expires", type=int, default=3600)
    args = parser.parse_args()
    
    token = generate_token(args.user_id, args.scopes, args.expires)
    print(f"\nToken for {args.user_id}:")
    print(token)