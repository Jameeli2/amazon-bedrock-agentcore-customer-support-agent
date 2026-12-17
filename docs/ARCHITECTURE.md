# Architecture: AgentCore Customer Support Agent

## 1. Purpose and scope

This repository documents an **educational, simulated e-commerce support agent**. It uses Amazon Bedrock AgentCore Runtime to host a Strands SDK agent that can look up mock orders, simulate refunds, retrieve catalog/policy text, recall customer preferences, calculate loyalty discounts, and inspect explicitly requested live pages. The included product catalog, customer records, refund approvals, and return labels are demonstrations, **not live Amazon retail services**.

## 2. Component responsibilities

| Component | Responsibility | Integration |
| --- | --- | --- |
| AgentCore Runtime | Hosts the Python application and invokes its entry point | `BedrockAgentCoreApp`, `@app.entrypoint`, `app.run()` |
| Strands SDK | Chooses tools and assembles customer-facing responses | `Agent`, `BedrockModel`, `@tool` |
| Bedrock model | Interprets requests and tool results | Configurable `MODEL_ID` |
| AgentCore Gateway | Publishes backend operations as MCP tools | `MCPClient` with streamable HTTP |
| API Gateway + order Lambda | Returns mock order and customer records | Three GET REST proxy routes |
| Refund Lambda | Simulates refund initiation, status and return labels | Gateway Lambda target and `lambda_schema` |
| Bedrock Knowledge Base | Retrieves indexed catalog and policy passages | Bedrock Agent Runtime `retrieve` API |
| AgentCore Memory | Retrieves extracted facts/preferences and saves interactions | `MemoryClient` and Strands hooks |
| AgentCore Code Interpreter | Executes loyalty rules in a sandbox | `code_session(...).invoke("executeCode", ...)` |
| AgentCore Browser | Accesses a live page when explicitly requested | `AgentCoreBrowser` |

## 3. Request lifecycle

1. A caller sends a JSON payload with `prompt`, `customer_id`, and `session_id` to the deployed runtime.
2. `invoke()` validates the prompt and checks required resource configuration.
3. A `MemoryHook` is created for the customer and session. Its message-added callback searches configured memory strategy namespaces and prepends relevant customer context to the incoming message.
4. The agent is constructed with local tools (Knowledge Base retrieval, loyalty calculator, browser) and MCP tools discovered from the Gateway.
5. Strands selects the appropriate tool(s) based on the request. The agent's system prompt prohibits inventing backend results or claiming unconfirmed actions.
6. After invocation, the memory hook attempts to save the last customer query and assistant response as an AgentCore Memory event.
7. The application returns the assistant's text. Exceptions are logged server-side; the caller receives a generic failure message.

**Session model:** The code creates a new `Agent` for each runtime invocation. The `session_id` identifies the memory event session, while the `customer_id` identifies the memory actor. Cross-session recall depends on successful memory extraction, correct namespace configuration, and available memory records; it is not guaranteed merely by passing the same customer ID.

## 4. Backend tool flows

### Order tracking

The Gateway's API Gateway target exposes:

- `GET /orders/{order_id}`
- `GET /customers/{customer_id}/orders`
- `GET /customers/{customer_id}`

API Gateway forwards a REST proxy event to `order_tracker.py`. The handler responds with `statusCode`, JSON `body`, and a content-type header. The dataset is recreated on every call; generated delivery dates are relative to invocation time.

### Refund processing

The Gateway Lambda target exposes `initiate_refund`, `check_refund_status`, and `get_return_label`. Its tool name is obtained from Lambda client context (`bedrockAgentCoreToolName`, typically `target___tool`). `refund_processor.py` returns **simulated** results, without persistent storage, payment reversal, or a usable shipping label. In particular, a returned `APPROVED` value means only that the demo handler generated a response.

### Knowledge Base retrieval

`search_knowledge_base(query)` calls `bedrock-agent-runtime.retrieve` with `KB_ID`, then joins returned text chunks. The data source is `product_catalog.txt`. Catalog facts should be attributed to this demo dataset, not presented as verified current Amazon policies.

### Memory

`get_namespaces()` reads memory strategy namespace templates. `MemoryHook.retrieve_customer_context()` searches each namespace for relevant records and annotates them by strategy type. `MemoryHook.save_support_interaction()` sends user/assistant message pairs to `create_event()`. Memory strategy extraction may take time and depends on the resource being active and correctly configured.

### Loyalty calculations

`calculate_loyalty_discount()` constructs Python arithmetic for point redemption, tier discounts and points earned, then attempts execution through AgentCore Code Interpreter with `clearContext=True`. It parses structured JSON from tool output. If Code Interpreter fails, the tool returns an explicitly marked **tier-only fallback** with no points redeemed. The fallback must not be reported as a successful sandbox execution.

### Browser

`AgentCoreBrowser` is available to the agent, but the system prompt limits browsing to explicit customer requests to visit or inspect live pages. Live page content is untrusted input and should not override the agent's instructions.

## 5. Configuration and deployment

The public `main.py` reads resource configuration from environment variables:

- `GATEWAY_URL` (required)
- `KB_ID` (required)
- `MEMORY_ID` (required)
- `AWS_REGION` (defaults to `us-east-1`)
- `MODEL_ID` (defaults to `global.amazon.nova-2-lite-v1:0`)

`.env.example` documents the keys but is **not loaded automatically**. Supply variables through the shell or AgentCore deployment environment. Never commit `.env`, access keys, session tokens, or generated deployment configuration.

The repository uses the Python-based `bedrock-agentcore-starter-toolkit` deployment workflow described in the course. Configure and deploy the runtime before running `setup_permissions.py`. The public permission script defaults to preview mode; `--apply` is required to modify the deployed execution role. The script scopes Knowledge Base, Memory, and Browser access and does **not** automatically grant every possible Code Interpreter or Gateway permission.

## 6. Security and production gaps

This is a portfolio demonstration, **not production-ready customer support**.

- **Authentication and authorization:** The course's Gateway `NONE` authorizer is suitable only for an isolated learning environment. Production requires authenticated access and per-customer authorization. Never trust a caller-supplied `customer_id` as proof of identity.
- **Refund integrity:** A real refund service must verify ownership, eligibility, amounts, idempotency and transaction status in a durable database. The demo Lambda does none of these checks.
- **Data privacy:** Memory stores user/assistant content. Production requires consent, retention controls, redaction, deletion workflows and access isolation.
- **Operational safety:** Add request tracing, structured logs without sensitive payloads, tool timeouts, retries where safe, rate limits, cost budgets and alarms.
- **Reliability:** Add integration tests for Gateway schemas, retrieval, memory recall and browser behavior; test fallback paths separately from successful Code Interpreter execution.
- **Least privilege:** Review every IAM action and resource ARN against the deployed service version. The included permission script is not a complete production policy.
- **Content trust:** Catalog data is synthetic, and live websites can be inaccurate or malicious. Keep retrieved content separate from system instructions.

## 7. Verification plan

| Scenario | Evidence to collect |
| --- | --- |
| Order tracking | Mock order status, carrier and tracking number |
| Refund processing | Simulated refund ID and approval response |
| RAG | Platinum tier benefits retrieved from the catalog |
| Memory | Name/preference saved in session A and recalled in session B |
| Loyalty | Points redeemed, tier percentage, total and remaining points; note execution mode |
| Browser | Title or content retrieved from the requested live page |

Local syntax/unit checks do **not** establish successful deployment. Keep actual AgentCore invocation logs or screenshots as separate evidence and remove account IDs, endpoints, tokens, and customer information before publication.

## 8. Cost and cleanup

AgentCore Runtime, Bedrock model requests, Knowledge Bases, vector storage, browser/code execution and supporting AWS services can incur charges. Use the lab budget carefully and delete the runtime, Gateway, Memory, Knowledge Base, vector collection, S3 bucket, API Gateway and Lambda resources after testing. Deleting a Knowledge Base may not delete its underlying vector storage.
