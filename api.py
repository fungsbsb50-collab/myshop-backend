from fastapi.middleware.cors import CORSMiddleware
from psycopg.rows import dict_row
from fastapi import FastAPI
from db import get_connection

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 允许 Next.js 访问
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/products")
def get_products(skip: int = 0, limit: int = 100):
    conn = get_connection()
    cur = conn.cursor(row_factory=dict_row)
    cur.execute("SELECT id, name, price, stock, category_id FROM products OFFSET %s LIMIT %s", (skip, limit, ))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return rows

@app.get("/products/{product_id}")
def get_prduct(product_id: int):
    conn = get_connection()
    cur = conn.cursor(row_factory=dict_row)
    cur.execute('SELECT id, name, price FROM products WHERE id = %s', (product_id, ))
    row = cur.fetchone()
    cur.close()
    conn.close()
    if row is None:
        return {"error": "Product not found"}
    return row

from pydantic import BaseModel

class ProductCreate(BaseModel):
    name: str
    price: float
    stock: int
    category_id: int
    status_id: int
    supplier_id: int
    cost: float

@app.post('/products')
def create_product(product: ProductCreate):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO products (name, price, stock, category_id, status_id, supplier_id, cost)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
        RETURNING id
    """, (product.name, product.price, product.stock, product.category_id, product.status_id, product.supplier_id, product.cost))
    new_id = cur.fetchone()[0]
    
    conn.commit()
    cur.close()
    conn.close()

    return {"success": f"Product {product.name} added", "id": new_id}

class ProductUpdate(BaseModel):
    price: float

@app.put('/products/{product_id}')
def update_product(product_id: int, product: ProductUpdate):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute('UPDATE products SET price = %s WHERE id = %s', (product.price, product_id))
    conn.commit()

    cur.close()
    conn.close()

    return {"success": f"Product {product_id} updated", "price": product.price}

@app.delete('/products/{product_id}')
def delete_product(product_id: int):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute('DELETE FROM products WHERE id = %s', (product_id, ))
    conn.commit()

    cur.close()
    conn.close()
    return {"success": f"Product {product_id} deleted"}

from pydantic import BaseModel
from typing import List

# 定义前端传过来的购物车格式
class CartItem(BaseModel):
    id: int
    quantity: int
    price: float

class CheckoutRequest(BaseModel):
    cart: List[CartItem]

@app.post("/checkout")
def checkout(request: CheckoutRequest):
    conn = get_connection()
    cur = conn.cursor(row_factory=dict_row)
    
    # 1. 算总价
    try:
        total_price = 0

        for item in request.cart:
            cur.execute("SELECT stock FROM products WHERE id = %s", (item.id,))
            product = cur.fetchone()

            if not product:
                return {"success": False, "error": f"商品 ID {item.id} 不存在"}
            
            if product["stock"] < item.quantity:
                return {"success": False, "error": f"商品 ID {item.id} 库存不足！"}

            total_price += item.price * item.quantity
    
        # 2. 插入订单主表，并拿到新订单的 id
        cur.execute("INSERT INTO orders (total_price) VALUES (%s) RETURNING id", (total_price,))
        order_id = cur.fetchone()["id"]
        
        # 3. 插入订单明细表
        for item in request.cart:
            cur.execute(
                "INSERT INTO order_items (order_id, product_id, quantity, price) VALUES (%s, %s, %s, %s)",
                (order_id, item.id, item.quantity, item.price)
            )

            cur.execute("UPDATE products SET stock = stock - %s WHERE id = %s", (item.quantity, item.id))
            
        # 4. 提交事务
        conn.commit()
        return {"success": True, "order_id": order_id, "total_price": total_price}
        
    except Exception as e:
        conn.rollback() # 如果报错，撤回所有操作
        return {"success": False, "error": str(e)}
    finally:
        cur.close()
        conn.close()

# 定义返回给前端的订单格式（可选，但规范一点好）
class OrderHistoryItem(BaseModel):
    product_name: str
    quantity: int
    price: float

class OrderHistory(BaseModel):
    order_id: int
    total_price: float
    created_at: str
    items: List[OrderHistoryItem]

@app.get("/orders")
def get_order():
    conn = get_connection()
    # 游标 1：用来查订单主表
    cur1 = conn.cursor(row_factory=dict_row)
    # 游标 2：用来查订单里的商品明细
    cur2 = conn.cursor(row_factory=dict_row)

    cur1.execute('SELECT id, total_price, created_at FROM orders ORDER BY id DESC')
    orders = cur1.fetchall()

    for order in orders:
        # 用 cur2 去查明细
        cur2.execute("""
            SELECT p.name AS product_name, oi.quantity, oi.price 
            FROM order_items AS oi 
            JOIN products AS p ON p.id = oi.product_id 
            WHERE oi.order_id = %s
        """, (order["id"],))
        
        order["items"] = cur2.fetchall()
        order["created_at"] = order["created_at"].strftime("%Y-%m-%d %H:%M:%S")

    cur1.close()
    cur2.close()
    conn.close()
    return orders


# cd python_advance
# python -m uvicorn api:app --reload 
# open the back end service
# http://127.0.0.1:8000/products