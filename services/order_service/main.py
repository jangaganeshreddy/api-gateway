"""
Order Service
Order management with flaky mode for circuit breaker testing.
"""

from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel
import random
import os

app = FastAPI(title="Order Service")

FLAKY_MODE = os.getenv("FLAKY_MODE", "false").lower() == "true"
FAIL_RATE = float(os.getenv("FAIL_RATE", "0.5"))

ORDERS = {
    1: {"id": 1, "user_id": "user1", "product_id": 1, "quantity": 2, "status": "completed"},
    2: {"id": 2, "user_id": "user1", "product_id": 3, "quantity": 1, "status": "pending"},
    3: {"id": 3, "user_id": "user2", "product_id": 2, "quantity": 5, "status": "shipped"}
}


class OrderCreate(BaseModel):
    product_id: int
    quantity: int


def maybe_fail():
    if FLAKY_MODE and random.random() < FAIL_RATE:
        raise HTTPException(status_code=503, detail="Service temporarily unavailable")


@app.get("/health")
def health():
    return {"status": "healthy", "service": "order-service", "flaky_mode": FLAKY_MODE}


@app.get("/orders")
def get_orders(x_user_id: str = Header(None)):
    maybe_fail()
    if x_user_id:
        user_orders = [o for o in ORDERS.values() if o["user_id"] == x_user_id]
        return {"orders": user_orders}
    return {"orders": list(ORDERS.values())}


@app.get("/orders/{order_id}")
def get_order(order_id: int):
    maybe_fail()
    if order_id not in ORDERS:
        raise HTTPException(status_code=404, detail="Order not found")
    return ORDERS[order_id]


@app.post("/orders")
def create_order(order: OrderCreate, x_user_id: str = Header(default="anonymous")):
    maybe_fail()
    new_id = max(ORDERS.keys()) + 1
    ORDERS[new_id] = {
        "id": new_id,
        "user_id": x_user_id,
        "product_id": order.product_id,
        "quantity": order.quantity,
        "status": "pending"
    }
    return ORDERS[new_id]


@app.delete("/orders/{order_id}")
def cancel_order(order_id: int):
    maybe_fail()
    if order_id not in ORDERS:
        raise HTTPException(status_code=404, detail="Order not found")
    ORDERS[order_id]["status"] = "cancelled"
    return ORDERS[order_id]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8004)