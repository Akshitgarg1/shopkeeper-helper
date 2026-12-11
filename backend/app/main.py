
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import customer, transaction

app = FastAPI(
    title="Shopkeeper Helper API",
    description="Kirana Ledger and Voice Assistant",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "Idempotency-Key"],
)

app.include_router(customer.router)
app.include_router(transaction.router)


@app.get("/")
def home():
    return {
        "message": "Welcome to Shopkeeper Helper",
        "status": "running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }
