
import requests

URL = "http://127.0.0.1:8000/transactions/manual"

payload = {
    "customer_id": 1,
    "idempotency_key": "idem-retry-2026-001",
    "type": "CREDIT_GIVEN",
    "amount": "50.00",
    "raw_input": "Idempotency test"
}

# First request
r1 = requests.post(URL, json=payload)
print("First request:", r1.status_code, r1.json())

# Exact retry
r2 = requests.post(URL, json=payload)
print("Exact retry:", r2.status_code, r2.json())

# Same key, different amount
changed_payload = payload.copy()
changed_payload["amount"] = "60.00"

r3 = requests.post(URL, json=changed_payload)
print("Changed payload:", r3.status_code, r3.json())
