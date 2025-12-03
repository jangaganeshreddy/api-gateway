"""
Product Service
CRUD operations for products.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import json

app = FastAPI(title="Product Service")

with open("data.json") as f:
    data = json.load(f)
    PRODUCTS = {p["id"]: p for p in data["products"]}


class Product(BaseModel):
    name: str
    price: float
    stock: int


@app.get("/health")
def health():
    return {"status": "healthy", "service": "product-service"}


@app.get("/products")
def get_products():
    return {"products": list(PRODUCTS.values())}


@app.get("/products/{product_id}")
def get_product(product_id: int):
    if product_id not in PRODUCTS:
        raise HTTPException(status_code=404, detail="Product not found")
    return PRODUCTS[product_id]


@app.post("/products")
def create_product(product: Product):
    new_id = max(PRODUCTS.keys()) + 1
    PRODUCTS[new_id] = {"id": new_id, **product.dict()}
    return PRODUCTS[new_id]


@app.put("/products/{product_id}")
def update_product(product_id: int, product: Product):
    if product_id not in PRODUCTS:
        raise HTTPException(status_code=404, detail="Product not found")
    PRODUCTS[product_id] = {"id": product_id, **product.dict()}
    return PRODUCTS[product_id]


@app.delete("/products/{product_id}")
def delete_product(product_id: int):
    if product_id not in PRODUCTS:
        raise HTTPException(status_code=404, detail="Product not found")
    del PRODUCTS[product_id]
    return {"message": "Product deleted"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)