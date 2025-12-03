# API Documentation

## Auth
- POST `/api/v1/auth/login` → Get token
- POST `/api/v1/auth/register` → Create user

## Products (Auth required)
- GET/POST/PUT/DELETE `/api/v1/products`

## Orders (Auth required)
- GET/POST/DELETE `/api/v1/orders`

## Users (Auth required)
- GET/PUT `/api/v1/users/me`

## Test Users
| user1 | pass123 | read access |
| user2 | pass456 | read+write |
| admin | admin123 | full access |