
import requests
from concurrent.futures import ThreadPoolExecutor

URL = "http://127.0.0.1:8000/transactions/manual"

def make_payment(key):
    payload = {
        "customer_id": 1,
        "idempotency_key": key,
        "type": "PAYMENT_RECEIVED",
        "amount": "300.00",
        "raw_input": "Concurrent payment test"
    }

    response = requests.post(URL, json=payload)

    return {
        "status": response.status_code,
        "response": response.json()
    }


with ThreadPoolExecutor(max_workers=2) as executor:

    results = list(executor.map(
        make_payment,
        ["concurrent-payment-A", "concurrent-payment-B"]
    ))

for result in results:
    print(result)
