"""Demo refund tools for an Amazon Bedrock AgentCore Gateway Lambda target.

Tools: initiate_refund, check_refund_status, get_return_label.
All results are simulated. No payment is reversed and no shipping label is issued.
Never connect this demonstration handler to real customer transactions.
"""

import json
import secrets
import string
from datetime import datetime, timedelta, timezone
from urllib.parse import quote


def _new_refund_id() -> str:
    alphabet = string.ascii_uppercase + string.digits
    return "REF-" + "".join(secrets.choice(alphabet) for _ in range(8))


def _response(status_code: int, body: dict) -> dict:
    return {"statusCode": status_code, "body": json.dumps(body)}


def lambda_handler(event, context):
    """Dispatch the Gateway tool name from Lambda client context."""
    if not isinstance(event, dict):
        return _response(400, {"error": "Invalid tool arguments"})

    client_context = getattr(context, "client_context", None)
    custom = getattr(client_context, "custom", None) or {}
    raw_tool = str(custom.get("bedrockAgentCoreToolName", ""))
    tool = raw_tool.split("___", 1)[-1]

    if tool == "initiate_refund":
        order_id = str(event.get("order_id") or "").strip()
        if not order_id:
            return _response(400, {"error": "order_id is required"})
        try:
            amount = float(event.get("amount", 0))
        except (TypeError, ValueError):
            return _response(400, {"error": "Invalid amount"})
        if not 0 <= amount <= 1000000:
            return _response(400, {"error": "Amount out of range"})
        return _response(200, {
            "refund_id": _new_refund_id(),
            "order_id": order_id,
            "status": "APPROVED",
            "amount": round(amount, 2),
            "message": "Demo refund approved. Credit appears in 3-5 business days (simulation only).",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "simulated": True,
        })

    if tool == "check_refund_status":
        refund_id = str(event.get("refund_id") or "").strip()
        if not refund_id:
            return _response(400, {"error": "refund_id is required"})
        return _response(200, {
            "refund_id": refund_id,
            "status": "PROCESSING",
            "eta": "2-3 business days",
            "simulated": True,
        })

    if tool == "get_return_label":
        order_id = str(event.get("order_id") or "").strip()
        if not order_id:
            return _response(400, {"error": "order_id is required"})
        return _response(200, {
            "order_id": order_id,
            "label_url": "https://example.invalid/return-label/" + quote(order_id, safe=""),
            "carrier": "UPS",
            "valid_until": (datetime.now(timezone.utc) + timedelta(days=30)).date().isoformat(),
            "simulated": True,
        })

    return _response(400, {"error": "Unknown tool"})
