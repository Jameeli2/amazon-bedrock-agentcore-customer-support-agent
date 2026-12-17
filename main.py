"""
Customer Support AI Agent
=========================
"""

import argparse
import asyncio
import boto3
import json
import logging
import os
import uuid
from typing import Dict

from bedrock_agentcore.memory import MemoryClient
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from bedrock_agentcore.tools.code_interpreter_client import code_session
from mcp.client.streamable_http import streamable_http_client
from strands import Agent, tool
from strands.hooks import (
    AfterInvocationEvent,
    HookProvider,
    HookRegistry,
    MessageAddedEvent,
)
from strands.models import BedrockModel
from strands.tools.mcp.mcp_client import MCPClient
from strands_tools.browser import AgentCoreBrowser


# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger("CSAI_Agent")


# ---------------------------------------------------------------------------
# AgentCore application
# ---------------------------------------------------------------------------

app = BedrockAgentCoreApp()

# Prevent interactive tool-consent prompts in the deployed runtime.



# ---------------------------------------------------------------------------
# AWS resource configuration
# ---------------------------------------------------------------------------

GATEWAY_URL = os.getenv("GATEWAY_URL", "").strip()
KB_ID = os.getenv("KB_ID", "").strip()
REGION = os.getenv("AWS_REGION", "us-east-1").strip()
MEMORY_ID = os.getenv("MEMORY_ID", "").strip()
MODEL_ID = os.getenv("MODEL_ID", "global.amazon.nova-2-lite-v1:0").strip()

def missing_configuration():
    return [key for key, val in (("GATEWAY_URL", GATEWAY_URL), ("KB_ID", KB_ID), ("MEMORY_ID", MEMORY_ID)) if not val]


# ---------------------------------------------------------------------------
# Model and AWS clients
# ---------------------------------------------------------------------------

model = BedrockModel(model_id=MODEL_ID)
memory_client = MemoryClient(region_name=REGION)
_bedrock_runtime = boto3.client(
    "bedrock-agent-runtime",
    region_name=REGION,
)


# ---------------------------------------------------------------------------
# Message helpers
# ---------------------------------------------------------------------------

def _message_role(message) -> str:
    """Return the role from a dictionary or Strands message object."""
    if isinstance(message, dict):
        return str(message.get("role", "")).lower()
    return str(getattr(message, "role", "")).lower()


def _message_content(message):
    """Return content from a dictionary or Strands message object."""
    if isinstance(message, dict):
        return message.get("content", [])
    return getattr(message, "content", [])


def _extract_plain_text(message) -> str:
    """Extract plain text while ignoring tool-use and tool-result blocks."""
    content = _message_content(message)

    if isinstance(content, str):
        return content.strip()
    if not isinstance(content, list):
        return ""

    text_parts = []
    for block in content:
        if isinstance(block, dict):
            if "toolResult" in block or "toolUse" in block:
                continue
            text = block.get("text")
        else:
            if getattr(block, "toolResult", None) is not None:
                continue
            if getattr(block, "toolUse", None) is not None:
                continue
            text = getattr(block, "text", None)

        if text:
            text_parts.append(str(text))

    return "\n".join(text_parts).strip()


def _replace_first_text(message, new_text: str) -> bool:
    """Replace the first text block in a message."""
    content = _message_content(message)
    if not isinstance(content, list):
        return False

    for block in content:
        if isinstance(block, dict) and "text" in block:
            block["text"] = new_text
            return True
        if not isinstance(block, dict) and hasattr(block, "text"):
            block.text = new_text
            return True

    return False


def _extract_agent_result(result) -> str:
    """Extract the first assistant text from an Agent result."""
    message = getattr(result, "message", None)

    if isinstance(message, dict):
        blocks = message.get("content", [])
        if isinstance(blocks, list):
            for block in blocks:
                if isinstance(block, dict) and block.get("text"):
                    return str(block["text"])

    if message is not None:
        text = _extract_plain_text(message)
        if text:
            return text

    content = getattr(result, "content", None)
    if isinstance(content, list):
        for block in content:
            if isinstance(block, dict) and block.get("text"):
                return str(block["text"])
            text = getattr(block, "text", None)
            if text:
                return str(text)

    if isinstance(result, str):
        return result
    return str(result)


# ---------------------------------------------------------------------------
# Memory namespace helper
# ---------------------------------------------------------------------------

def get_namespaces(mem_client: MemoryClient, memory_id: str) -> Dict:
    """Return a mapping of strategy type to namespace template."""
    response = mem_client.get_memory_strategies(memory_id)

    if isinstance(response, dict):
        strategies = (
            response.get("memoryStrategies")
            or response.get("strategies")
            or response.get("items")
            or []
        )
    else:
        strategies = response or []

    namespaces = {}
    for strategy in strategies:
        if not isinstance(strategy, dict):
            continue

        strategy_type = (
            strategy.get("type")
            or strategy.get("strategyType")
            or strategy.get("memoryStrategyType")
        )
        templates = (
            strategy.get("namespaceTemplates")
            or strategy.get("namespaces")
            or []
        )
        if strategy_type and templates:
            namespaces[strategy_type] = templates[0]

    return namespaces


# ---------------------------------------------------------------------------
# Long-term memory hook
# ---------------------------------------------------------------------------

class MemoryHook(HookProvider):
    """Retrieve and save long-term customer context."""

    def __init__(
        self,
        actor_id: str,
        session_id: str,
        memory_client: MemoryClient,
        memory_id: str,
    ):
        self.actor_id = actor_id
        self.session_id = session_id
        self.memory_client = memory_client
        self.memory_id = memory_id

        try:
            self.namespaces = get_namespaces(
                self.memory_client,
                self.memory_id,
            )
        except Exception:
            logger.exception("Unable to load memory namespaces")
            self.namespaces = {}

    def retrieve_customer_context(self, event: MessageAddedEvent):
        """Retrieve memories and prepend them to a user message."""
        try:
            messages = event.agent.messages
            if not messages:
                return

            message = messages[-1]
            if _message_role(message) != "user":
                return

            query = _extract_plain_text(message)
            if not query:
                return

            memory_lines = []
            for strategy_type, namespace_template in self.namespaces.items():
                namespace = namespace_template.format(
                    actorId=self.actor_id,
                    sessionId=self.session_id,
                )

                try:
                    results = self.memory_client.retrieve_memories(
                        memory_id=self.memory_id,
                        namespace=namespace,
                        query=query,
                        top_k=5,
                    )
                except TypeError:
                    results = self.memory_client.retrieve_memories(
                        self.memory_id,
                        namespace,
                        query,
                        top_k=5,
                    )

                if isinstance(results, dict):
                    records = (
                        results.get("memoryRecords")
                        or results.get("memories")
                        or results.get("results")
                        or []
                    )
                else:
                    records = results or []

                for record in records:
                    memory_text = ""
                    if isinstance(record, str):
                        memory_text = record
                    elif isinstance(record, dict):
                        record_content = record.get("content", {})
                        if isinstance(record_content, dict):
                            memory_text = (
                                record_content.get("text")
                                or record_content.get("memory")
                                or record_content.get("value")
                                or ""
                            )
                        else:
                            memory_text = str(record_content)

                        if not memory_text:
                            memory_text = (
                                record.get("text")
                                or record.get("memory")
                                or ""
                            )
                    else:
                        memory_text = str(record)

                    if memory_text:
                        memory_lines.append(f"[{strategy_type}] {memory_text}")

            if not memory_lines:
                return

            enriched_query = (
                "Customer Context:\n"
                + "\n".join(memory_lines)
                + "\n\n"
                + query
            )
            _replace_first_text(message, enriched_query)

        except Exception:
            logger.exception("Memory retrieval failed")

    def save_support_interaction(self, event: AfterInvocationEvent):
        """Save the final user and assistant messages to memory."""
        try:
            messages = event.agent.messages
            if not messages:
                return

            customer_query = ""
            agent_response = ""

            for message in reversed(messages):
                role = _message_role(message)
                text = _extract_plain_text(message)
                if not text:
                    continue

                if role == "assistant" and not agent_response:
                    agent_response = text
                elif role == "user" and not customer_query:
                    if text.startswith("Customer Context:") and "\n\n" in text:
                        text = text.split("\n\n", 1)[1]
                    customer_query = text

                if customer_query and agent_response:
                    break

            if not customer_query or not agent_response:
                return

            self.memory_client.create_event(
                memory_id=self.memory_id,
                actor_id=self.actor_id,
                session_id=self.session_id,
                messages=[
                    (customer_query, "USER"),
                    (agent_response, "ASSISTANT"),
                ],
            )
        except Exception:
            logger.exception("Memory save failed")

    def register_hooks(self, registry: HookRegistry) -> None:
        """Register memory retrieval and persistence callbacks."""
        registry.add_callback(
            MessageAddedEvent,
            self.retrieve_customer_context,
        )
        registry.add_callback(
            AfterInvocationEvent,
            self.save_support_interaction,
        )


# ---------------------------------------------------------------------------
# Knowledge Base tool
# ---------------------------------------------------------------------------

@tool
def search_knowledge_base(query: str) -> str:
    """Search the product catalogue and support knowledge base."""
    if not KB_ID:
        return "Knowledge base not configured."

    try:
        response = _bedrock_runtime.retrieve(
            knowledgeBaseId=KB_ID,
            retrievalQuery={"text": query},
        )
        results = response.get("retrievalResults", [])
        if not results:
            return "No relevant information found in the knowledge base."

        chunks = []
        for result in results:
            text = result.get("content", {}).get("text", "")
            if text:
                chunks.append(text)

        if not chunks:
            return "No relevant information found in the knowledge base."
        return "\n---\n".join(chunks)

    except Exception as exc:
        logger.exception("Knowledge Base search failed")
        return f"Knowledge base search failed: {exc}"


# ---------------------------------------------------------------------------
# Code Interpreter result helper
# ---------------------------------------------------------------------------

LOYALTY_RESULT_FIELDS = {
    "points_redeemed",
    "tier_discount_pct",
    "final_total",
    "remaining_points",
}


def _is_loyalty_result(value) -> bool:
    return isinstance(value, dict) and LOYALTY_RESULT_FIELDS.issubset(value)


def _find_loyalty_json(value, visited=None):
    """Recursively locate loyalty JSON in Code Interpreter output."""
    if visited is None:
        visited = set()
    if value is None:
        return None

    if not isinstance(value, (str, int, float, bool)):
        object_id = id(value)
        if object_id in visited:
            return None
        visited.add(object_id)

    if _is_loyalty_result(value):
        return value

    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None

        candidates = [text]
        candidates.extend(line.strip() for line in text.splitlines() if line.strip())

        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace >= 0 and last_brace > first_brace:
            candidates.append(text[first_brace:last_brace + 1])

        for candidate in candidates:
            try:
                parsed = json.loads(candidate)
            except (json.JSONDecodeError, TypeError):
                continue

            if _is_loyalty_result(parsed):
                return parsed
            nested = _find_loyalty_json(parsed, visited)
            if nested is not None:
                return nested
        return None

    if isinstance(value, dict):
        for nested_value in value.values():
            parsed = _find_loyalty_json(nested_value, visited)
            if parsed is not None:
                return parsed
        return None

    if isinstance(value, (list, tuple, set)):
        for nested_value in value:
            parsed = _find_loyalty_json(nested_value, visited)
            if parsed is not None:
                return parsed
        return None

    for method_name in ("model_dump", "to_dict"):
        method = getattr(value, method_name, None)
        if callable(method):
            try:
                parsed = _find_loyalty_json(method(), visited)
                if parsed is not None:
                    return parsed
            except Exception:
                pass

    attributes = getattr(value, "__dict__", None)
    if isinstance(attributes, dict):
        parsed = _find_loyalty_json(attributes, visited)
        if parsed is not None:
            return parsed

    try:
        return _find_loyalty_json(str(value), visited)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Loyalty discount tool
# ---------------------------------------------------------------------------

@tool
def calculate_loyalty_discount(
    loyalty_points: int,
    tier: str,
    order_total: float,
    product_category: str = "standard",
) -> str:
    """Calculate point redemption and tier discounts with Code Interpreter."""
    loyalty_points = max(0, int(loyalty_points))
    order_total = max(0.0, float(order_total))
    tier = str(tier).strip().title()
    product_category = str(product_category).strip().lower()

    code = f'''
import json
import math

earn_rates = {{"standard": 1, "device": 2, "fresh": 5}}
tier_rates = {{"Silver": 0.00, "Gold": 0.10, "Platinum": 0.15}}

loyalty_points = {loyalty_points}
tier = {json.dumps(tier)}
order_total = {order_total}
product_category = {json.dumps(product_category)}

earn_rate = earn_rates.get(product_category, earn_rates["standard"])
tier_rate = tier_rates.get(tier, 0.00)
maximum_redeemable_points = int(order_total * 0.50 * 100)
redeemed_blocks = min(loyalty_points // 500, maximum_redeemable_points // 500)
points_redeemed = redeemed_blocks * 500
points_discount = points_redeemed / 100.0
subtotal_after_points = max(0.0, order_total - points_discount)
tier_discount = subtotal_after_points * tier_rate
final_total = max(0.0, subtotal_after_points - tier_discount)
total_savings = order_total - final_total
points_earned = int(math.floor(final_total * earn_rate))
remaining_points = loyalty_points - points_redeemed + points_earned

result = {{
    "loyalty_points": loyalty_points,
    "tier": tier,
    "product_category": product_category,
    "order_total": round(order_total, 2),
    "points_redeemed": points_redeemed,
    "points_discount": round(points_discount, 2),
    "subtotal_after_points": round(subtotal_after_points, 2),
    "tier_discount_pct": round(tier_rate * 100, 2),
    "tier_discount": round(tier_discount, 2),
    "total_savings": round(total_savings, 2),
    "final_total": round(final_total, 2),
    "points_earned": points_earned,
    "remaining_points": remaining_points,
}}

print(json.dumps(result))
'''

    try:
        with code_session(REGION) as session:
            events = session.invoke(
                "executeCode",
                {
                    "code": code,
                    "language": "python",
                    "clearContext": True,
                },
            )
            all_events = list(events)

            parsed_result = _find_loyalty_json(all_events)
            if parsed_result is None:
                raise RuntimeError(
                    "Code Interpreter did not return a valid loyalty JSON result."
                )

            return json.dumps(parsed_result, sort_keys=True)

    except Exception as exc:
        logger.exception(
            "Code Interpreter failed; using tier-only fallback calculation"
        )

        tier_rates = {
            "Silver": 0.00,
            "Gold": 0.10,
            "Platinum": 0.15,
        }
        tier_rate = tier_rates.get(tier, 0.00)

        # Required fallback: no point redemption without Code Interpreter.
        points_redeemed = 0
        points_discount = 0.00
        subtotal_after_points = round(order_total, 2)
        tier_discount = round(order_total * tier_rate, 2)
        final_total = round(max(0.0, order_total - tier_discount), 2)

        fallback_result = {
            "calculation_mode": "fallback",
            "warning": (
                "Code Interpreter was unavailable. "
                "Only the tier discount was applied."
            ),
            "error": str(exc),
            "loyalty_points": loyalty_points,
            "tier": tier,
            "product_category": product_category,
            "order_total": round(order_total, 2),
            "points_redeemed": points_redeemed,
            "points_discount": points_discount,
            "subtotal_after_points": subtotal_after_points,
            "tier_discount_pct": round(tier_rate * 100, 2),
            "tier_discount": tier_discount,
            "total_savings": tier_discount,
            "final_total": final_total,
            "points_earned": 0,
            "remaining_points": loyalty_points,
        }

        return json.dumps(
            fallback_result,
            sort_keys=True,
        )


# ---------------------------------------------------------------------------
# Agent configuration
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """
You are an intelligent customer-support assistant for an e-commerce
platform.

Use the Gateway tools for:
- looking up orders;
- obtaining customer details;
- initiating refunds;
- checking refund status;
- generating return labels.

Use the Knowledge Base tool for:
- product information;
- return and warranty policies;
- loyalty-program benefits;
- order-status definitions.

Use the loyalty calculator for exact loyalty-discount calculations.
Use the browser tool only when the customer explicitly asks you to visit
or inspect a live webpage.

Rules:
- Never invent an order, refund, product, policy, calculation, or webpage result.
- Use tools when the requested information depends on a backend system.
- Respect customer communication preferences found in memory.
- Do not claim an action succeeded unless the relevant tool confirms it.
- Keep responses clear and include important values returned by tools.
- Copy loyalty calculation values exactly from the loyalty tool.
- Gold tier is 10%, Platinum tier is 15%, and Silver tier is 0%.
- Never recalculate or substitute a different loyalty-tier percentage.
- For loyalty discounts, report points_redeemed, tier_discount_pct,
  final_total, and remaining_points exactly as returned by the tool.
"""


# ---------------------------------------------------------------------------
# AgentCore entry point
# ---------------------------------------------------------------------------

@app.entrypoint
async def invoke(payload, context=None):
    """Handle one AgentCore invocation."""
    try:
        if not isinstance(payload, dict):
            return {"error": "The request payload must be a JSON object."}

        user_input = str(payload.get("prompt", "")).strip()
        actor_id = str(payload.get("customer_id") or "anonymous-customer")
        session_id = str(payload.get("session_id") or uuid.uuid4())

        if not user_input:
            return {"error": "The prompt field is required."}
        missing = missing_configuration()
        if missing:
            return {"error": "Missing configuration: " + ", ".join(missing)}

        memory_hook = MemoryHook(
            actor_id=actor_id,
            session_id=session_id,
            memory_client=memory_client,
            memory_id=MEMORY_ID,
        )
        agent_core_browser = AgentCoreBrowser(region=REGION)
        tools = [
            search_knowledge_base,
            calculate_loyalty_discount,
            agent_core_browser.browser,
        ]

        mcp_client = MCPClient(
            lambda: streamable_http_client(GATEWAY_URL)
        )

        with mcp_client:
            tools.extend(mcp_client.list_tools_sync())
            agent = Agent(
                model=model,
                tools=tools,
                hooks=[memory_hook],
                system_prompt=SYSTEM_PROMPT,
            )
            result = agent(user_input)

        return _extract_agent_result(result)

    except Exception as exc:
        logger.exception("Agent invocation failed")
        return {
            "error": "The customer-support agent could not complete the request.",
        }


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():
    """Run one invocation from the command line."""
    parser = argparse.ArgumentParser()
    parser.add_argument("payload", type=str)
    args = parser.parse_args()
    response = asyncio.run(invoke(json.loads(args.payload)))
    print(response)


if __name__ == "__main__":
    app.run()

    # For local CLI testing:
    # 1. Comment out app.run()
    # 2. Uncomment main()
    # main()
