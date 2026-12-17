"""Demo order-tracking Lambda for API Gateway REST proxy integration.

Routes:
  GET /orders/{order_id}
  GET /customers/{customer_id}/orders
  GET /customers/{customer_id}

All customer and order records are synthetic demonstration data. This is not
connected to Amazon retail systems. Do not use for real customer data.
"""

import json
from datetime import datetime, timedelta, timezone


def _orders():
    """Build fresh mock records for each invocation."""
    now = datetime.now(timezone.utc)
    return {
        "ORD-001": {
            "order_id": "ORD-001", "customer_id": "CUST-123", "status": "SHIPPED",
            "items": [{"name": "Wireless Headphones Pro", "qty": 1, "price": 89.99}],
            "total": 89.99, "tracking_number": "TRK987654321", "carrier": "UPS",
            "estimated_delivery": (now + timedelta(days=2)).strftime("%Y-%m-%d"),
        },
        "ORD-002": {
            "order_id": "ORD-002", "customer_id": "CUST-123", "status": "DELIVERED",
            "items": [{"name": "Kindle Paperwhite", "qty": 1, "price": 139.99}],
            "total": 139.99, "tracking_number": "TRK123456789", "carrier": "USPS",
            "delivered_date": (now - timedelta(days=3)).strftime("%Y-%m-%d"),
        },
        "ORD-003": {
            "order_id": "ORD-003", "customer_id": "CUST-456", "status": "PROCESSING",
            "items": [
                {"name": "Echo Dot 5th Gen", "qty": 2, "price": 49.99},
                {"name": "Smart Plug", "qty": 1, "price": 24.99},
            ],
            "total": 124.97,
            "estimated_delivery": (now + timedelta(days=5)).strftime("%Y-%m-%d"),
        },
    }


def _customers():
    return {
        "CUST-123": {"name": "Jane Smith", "loyalty_points": 4250, "tier": "Gold"},
        "CUST-456": {"name": "Bob Johnson", "loyalty_points": 890, "tier": "Silver"},
    }


def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def lambda_handler(event, context):
    """Handle one API Gateway REST Lambda-proxy event."""
    if not isinstance(event, dict):
        return _response(400, {"error": "Invalid request"})

    resource = event.get("resource", "")
    method = str(event.get("httpMethod", "")).upper()
    params = event.get("pathParameters") or {}
    if not isinstance(params, dict):
        return _response(400, {"error": "Invalid path parameters"})
    if method != "GET":
        return _response(405, {"error": "Method not allowed"})

    orders = _orders()
    customers = _customers()

    if resource == "/orders/{order_id}":
        order_id = str(params.get("order_id") or "").upper()
        order = orders.get(order_id)
        return _response(200, order) if order else _response(404, {"error": "Order not found"})

    if resource == "/customers/{customer_id}/orders":
        cid = str(params.get("customer_id") or "").upper()
        result = [order for order in orders.values() if order["customer_id"] == cid]
        return _response(200, {"customer_id": cid, "orders": result}) if result else _response(404, {"error": "No orders found"})

    if resource == "/customers/{customer_id}":
        cid = str(params.get("customer_id") or "").upper()
        customer = customers.get(cid)
        return _response(200, customer) if customer else _response(404, {"error": "Customer not found"})

    return _response(404, {"error": "Route not found"})
