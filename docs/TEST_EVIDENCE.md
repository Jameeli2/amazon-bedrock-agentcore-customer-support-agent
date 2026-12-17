# Test Evidence Guide

The screenshots document an educational AWS AgentCore deployment. They are historical test outputs, not proof that the public, environment-configured portfolio code has been redeployed or retested.

| Evidence | Screenshot | Observation |
| --- | --- | --- |
| Deployment | `01-successful-agentcore-deployment.png` | Direct-code deployment reports success. |
| Order tracking | `01-order-tracking.png` | ORD-001: SHIPPED, UPS, tracking TRK987654321, $89.99. |
| Refund processing | `02-refund-processing.png` | ORD-002: simulated APPROVED refund for $139.99, 3-5 business days. |
| Knowledge Base | `03-knowledge-base-rag.png` | Platinum: same-day shipping, 15% discount, priority support. |
| Memory session A | `04a-memory-session-a.png` | User says their name is Jane and prefers concise replies. |
| Memory session B | `04b-memory-session-b-recall.png` | New session recalls Jane and concise preference. |
| Loyalty fallback | `05-loyalty-discount.png` | 0 points redeemed, Gold 10%, $135.00 final, 4250 remaining; CloudWatch trace identifies Code Interpreter JSON parsing failure. |
| Loyalty full-result output | `05a-loyalty-code-interpreter-success.png` | 4000 redeemed, Gold 10%, $99.00 final, 349 remaining. This screenshot alone does not prove Code Interpreter execution. |
| Browser | `06-browser-tool.png` | Agent reports title of requested Udacity page. |
| Gateway targets | `07a-gateway-target-types.png` | Gateway lists Lambda and API Gateway targets as READY. |
| API Gateway result | `07b-api-gateway-order-result.png` | Order-tracking response visible. |
| Refund tool result | `07c-lambda-refund-result.png` | Refund response visible. |
| Tool traces | `07d-gateway-tool-traces.png` | Logs show order and refund tool invocations, and a loyalty fallback error. |

## Interpretation and limitations

- A separate early screenshot displays an **incorrect 15% discount for Gold**. Do not use that screenshot as evidence of correct loyalty calculations.
- The Code Interpreter log shows a failure to parse valid loyalty JSON in one run. The fallback correctly used the 10% Gold tier discount without point redemption.
- The $99.00 full-calculation result matches the project's arithmetic, but a successful Code Interpreter tool execution needs corroborating tool logs to be asserted as such.
- All orders, customers, refunds, and return labels are simulated.
- Before publication, redact AWS account IDs, resource ARNs, session/request identifiers, gateway identifiers, and lab-specific browser addresses from screenshots. Redaction must not change the actual results or conceal failures.
- Some evidence images may be uploaded with `.png.png` extensions; normalize filenames to `.png` when packaging.
