
from fastapi import FastAPI

from app.api.routes import customer, transaction

app = FastAPI(
    title="Shopkeeper Helper API",
    description="Kirana Ledger and Voice Assistant",
    version="1.0.0"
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
