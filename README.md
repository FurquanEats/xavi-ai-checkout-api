# Checkout API 

A robust, transaction-safe backend API endpoint for processing e-commerce checkouts, built with Python and FastAPI.

## System Design & Architecture
This endpoint is designed to handle high-concurrency checkout scenarios safely. Key design decisions include:
* **ACID Transactions:** All database operations (order creation, item logging, stock deduction) are wrapped in a single transaction. If any step fails, the entire operation rolls back to prevent partial updates.
* **Concurrency Control:** Utilizes PostgreSQL row-level locking (`SELECT ... FOR UPDATE`) to prevent race conditions and overselling when multiple users attempt to buy the same item simultaneously.
* **Deadlock Prevention:** Product IDs are sorted prior to locking to ensure consistent lock acquisition orders across concurrent requests.
* **Strict Validation:** Leverages Pydantic for rigorous request payload validation (e.g., rejecting empty arrays, zero/negative quantities, and missing fields) before hitting the database.

## Tech Stack
* **Framework:** FastAPI
* **Database:** PostgreSQL
* **Driver:** psycopg2
* **Validation:** Pydantic

## Local Setup & Running

1. **Install Dependencies:**
   pip install fastapi uvicorn psycopg2-binary pydantic

2. **Database Configuration:**
Update the connection string in get_db_connection() within main.py to point to your local or remote PostgreSQL instance:
psycopg2.connect("dbname=your_db user=your_user password=your_password")


3. **Start the Server:**
uvicorn main:app --reload

**Testing the API:**
FastAPI automatically generates interactive Swagger UI documentation. Once the server is running, navigate to:
http://127.0.0.1:8000/docs