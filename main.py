from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field
import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List

app = FastAPI()

def get_db_connection():
    return psycopg2.connect("dbname=shop user=admin password=secret")

# Validation Models
class Item(BaseModel):
    productId: int
    quantity: int = Field(gt=0)

class CheckoutRequest(BaseModel):
    userId: int
    items: List[Item] = Field(min_length=1)


# The Endpoint
@app.post("/checkout", status_code=status.HTTP_201_CREATED)
def process_checkout(request: CheckoutRequest):
    item_map = {}
    for item in request.items:
        item_map[item.productId] = item_map.get(item.productId, 0) + item.quantity

        # Sorting product IDs before locking them in the database. 
        product_ids = sorted(list(item_map.keys()))

        conn = get_db_connection()
        cur = conn.cursor(cursor_factory=RealDictCursor)

        try:
            # Validate User Exists
            cur.execute("SELECT id FROM users WHERE id = %s;", (request.userId,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="User not found")
            
            # Lock products and validate stock
            cur.execute("""
                SELECT id, price_cents, stock 
                FROM products
                WHERE id = ANY(%s)
                ORDER BY id; 
                FOR UPDATE;
            """, (product_ids,))

            products = cur.fetchall()

# Edge Case: Product does not exist 
            if len(products) != len(product_ids):
                raise HTTPException(status_code=404, detail="One or more products do not exist")
            
            total_cents = 0
            order_items_data = []

        # Processing items and validating stock
            for p in products:
                p_id = p['id']
                requested_qty = item_map[p_id]

# Edge Case: Insufficient stock
                if p['stock'] < requested_qty:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Insufficient stock for product ID {p_id}"
                    )
                
                line_total = p['price_cents'] * requested_qty
                total_cents += line_total

                # Storing price snapshot for the order_items table
                order_items_data.append({
                    "product_id": p_id,
                    "quantity": requested_qty,
                    "price_cents": p['price_cents']
                })

            # BONUS
            if total_cents > 10000:
                total_cents = int(total_cents * 0.9)

            #Insert order
            cur.execute("""
                INSERT INTO orders (user_id, total_cents)
                VALUES (%s, %s) RETURNING id;
            """, (request.userId, total_cents))
            order_id = cur.fetchone()['id']

            # Insert Order items and Deduct Stock
            for item in order_items_data:
                cur.execute("""
                    INSERT INTO order_items (order_id, product_id, quantity, price_cents)
                    VALUES (%s, %s, %s, %s);
                """, (order_id, item['product_id'], item['quantity'], item['price_cents']))

                cur.execute("""
                    UPDATE products 
                    SET stock = stock - %s
                    WHERE id = %s;
                """, (item['quantity'], item['product_id']))

                # Commit Transaction
                conn.commit()

                return {"orderId": order_id, "totalCents": total_cents}

        except HTTPException:
            # Rollback if any validation fails
            conn.rollback()
            raise 
        except Exception as e:
            # If database crashes or any unexpected error occurs, rollback
            conn.rollback()
            raise HTTPException(status_code=500, detail="Internal Server Error")
        finally:
            cur.close()
            conn.close()                                  
