# 🤖 AI Customer Support Agent with Amazon Bedrock AgentCore

### An Intelligent, Cloud-Native AI Customer Support System

![Python](https://img.shields.io/badge/Python-3.13-blue)
![AWS](https://img.shields.io/badge/AWS-Amazon_Bedrock-orange)
![AI](https://img.shields.io/badge/AI-Agentic_AI-purple)
![MCP](https://img.shields.io/badge/Protocol-MCP-green)
![License](https://img.shields.io/badge/License-MIT-yellow)

## 📌 Project Overview

This project demonstrates the development of an intelligent,
cloud-native AI customer support agent using Amazon Bedrock
AgentCore and the Strands Agents SDK.

The system integrates multiple AWS services to deliver
conversational customer support, including order tracking,
refund processing, product recommendations, loyalty rewards
calculations, and real-time web browsing.

The project was developed as part of the Udacity AI engineering
programme to demonstrate practical skills in agentic AI,
cloud deployment, Retrieval-Augmented Generation (RAG),
and enterprise AI system integration.

---

## 🎯 Project Objectives

The primary objectives were to:

- Deploy an AI agent using Amazon Bedrock AgentCore Runtime.
- Integrate external backend services using MCP.
- Implement Retrieval-Augmented Generation.
- Maintain customer preferences across conversations.
- Perform accurate loyalty discount calculations.
- Enable real-time web browsing.
- Build a modular, extensible AI agent architecture.

---

## 🏗️ System Architecture

The solution combines the following components:

**Customer Interface**
- Receives natural-language customer requests.

**Strands AI Agent**
- Interprets customer requests.
- Selects appropriate tools.
- Coordinates multi-step workflows.

**Amazon Bedrock AgentCore Runtime**
- Hosts and executes the AI agent.

**AgentCore Gateway**
- Exposes backend services through MCP.

**AWS Lambda and API Gateway**
- Handle order tracking and refund processing.

**Amazon Bedrock Knowledge Base**
- Retrieves product information and return policies.

**AgentCore Memory**
- Stores customer preferences and conversation context.

**AgentCore Code Interpreter**
- Executes loyalty discount calculations.

**AgentCore Browser**
- Retrieves information from live websites.

---

## 🚀 Key Features

### 1. 📦 Intelligent Order Tracking

Customers can request order information through natural
conversation.

Example:

"Can you track order ORD-001?"

The agent uses AgentCore Gateway and AWS Lambda to retrieve:

- Order status
- Tracking number
- Shipping carrier
- Estimated delivery date

### 2. 💳 Automated Refund Processing

Customers can initiate returns and refund requests.

Example:

"I want to return my Kindle Paperwhite from order ORD-002."

The agent integrates with a Lambda-backed refund service
to process eligible requests and return refund information.

### 3. 📚 Retrieval-Augmented Generation (RAG)

The agent retrieves relevant information from an Amazon
Bedrock Knowledge Base.

Supported queries include:

- Product specifications
- Return policies
- Loyalty programme benefits
- Product recommendations

This approach grounds responses in the available
product catalogue and policy documentation.

### 4. 🧠 Persistent Customer Memory

AgentCore Memory enables the assistant to retrieve
customer information across separate sessions.

Examples include:

- Customer names
- Communication preferences
- Previously shared information

This supports more personalised customer interactions.

### 5. 🧮 Loyalty Discount Calculations

The agent uses AgentCore Code Interpreter to execute
Python-based calculations.

Supported calculations include:

- Loyalty points redemption
- Membership tier discounts
- Final purchase totals
- Remaining loyalty points

A tier-only fallback calculation is included for
situations where the Code Interpreter is unavailable.

### 6. 🌐 Real-Time Web Browsing

The agent integrates with AgentCore Browser to retrieve
information from live websites.

This extends its capabilities beyond stored
knowledge-base information.

---

## 🛠️ Technology Stack

| Technology | Purpose |
|------------|---------|
| Python 3.13 | Agent implementation |
| Amazon Bedrock | Foundation model access |
| Amazon Nova Lite | Language model |
| Strands Agents SDK | Agent orchestration |
| AgentCore Runtime | Cloud deployment |
| AgentCore Gateway | MCP tool integration |
| AWS Lambda | Backend business logic |
| Amazon API Gateway | REST API integration |
| Bedrock Knowledge Base | RAG retrieval |
| AgentCore Memory | Cross-session memory |
| AgentCore Code Interpreter | Sandboxed calculations |
| AgentCore Browser | Web browsing |
| Amazon S3 | Knowledge-base data storage |
| Amazon CloudWatch | Logging and monitoring |

---


## Project Structure

- `main.py` — Strands agent and AgentCore runtime entry point
- `pyproject.toml` — Python dependencies
- `product_catalog.txt` — educational Knowledge Base data
- `setup_permissions.py` — scoped IAM policy setup
- `.env.example` — environment-variable template
- `.gitignore` — local secrets and generated-file exclusions
- `lambda/order_tracker.py` — mock order/customer REST Lambda
- `lambda/refund_processor.py` — simulated refund Lambda
- `lambda/lambda_schema` — Gateway tool definitions
- `docs/ARCHITECTURE.md` — technical design and production limitations
- `docs/TEST_EVIDENCE.md` — evidence interpretation and caveats
- `docs/REFLECTION.md` — project reflection
- `Screenshots/` — cropped test outputs, after upload

## Test Evidence

The screenshots below show test responses from the Udacity AWS lab. The published portfolio code uses environment variables and has not been independently redeployed with those changes. Backend orders and refunds are simulated.

## 📸 Test Evidence

The screenshots below demonstrate the AI customer support agent's functionality in the Udacity AWS environment.

### 🚀 Successful AgentCore Deployment

![AgentCore Deployment](Screenshots/01-successful-agentcore-deployment.png.png)

### 📦 Order Tracking

![Order Tracking](Screenshots/01-order-tracking.png.png)

### 💳 Refund Processing

![Refund Processing](Screenshots/02-refund-processing.png.png)

### 📚 Knowledge Base RAG

![Knowledge Base RAG](Screenshots/03-knowledge-base-rag.png.png)

### 🧠 Cross-Session Memory

**Session A: Customer Introduction**

![Memory Session A](Screenshots/04a-memory-session-a.png.png)

**Session B: Customer Preference Recall**

![Memory Session B](Screenshots/04b-memory-session-b-recall.png.png)

### 🧮 Loyalty Discount Calculation

**Full calculation output**

![Loyalty Calculation](Screenshots/05-loyalty-discount.png.png)

**Tier-only fallback**

![Loyalty Fallback](Screenshots/05a-loyalty-code-interpreter-success.png.png)

The fallback applies the Gold tier's 10% discount without redeeming loyalty points when Code Interpreter output cannot be parsed.

### 🌐 Browser Tool

![Browser Tool](Screenshots/06-browser-tool.png.png)

### 🔗 MCP Gateway Integration

**Gateway Targets**

![Gateway Targets](Screenshots/07a-gateway-target-types.png.png)

**API Gateway Order Tracking**

![API Gateway](Screenshots/07b-api-gateway-order-result.png.png)

**Lambda Refund Processing**

![Lambda Refund](Screenshots/07c-lambda-refund-result.png.png)

**Gateway Tool Execution Logs**

![Gateway Logs](Screenshots/07d-gateway-tool-traces.png.png)

---

## ⚙️ Implementation Overview

### Agent Deployment

The application uses:

- `BedrockAgentCoreApp`
- `@app.entrypoint`
- `app.run()`

These components provide the application's runtime
entry point.

### MCP Integration

The agent connects to AgentCore Gateway using:

- `MCPClient`
- `streamable_http_client`

Gateway tools provide access to order-tracking
and refund-processing services.

### Knowledge Base Integration

A custom `search_knowledge_base` tool calls the
Amazon Bedrock Retrieve API.

Retrieved text is supplied to the agent to support
grounded responses.

### Memory Integration

A custom `MemoryHook` manages customer context
retrieval and interaction persistence.

### Code Interpreter Integration

A custom `calculate_loyalty_discount` tool
executes Python calculations in a sandboxed environment.

---

## 🧪 Functional Testing

The project defines six functional test scenarios.

| Test | Capability | Expected Result |
|------|------------|-----------------|
| 1 | Order Tracking | Shipping details returned |
| 2 | Refund Processing | Refund confirmation returned |
| 3 | Knowledge Base RAG | Loyalty benefits retrieved |
| 4 | Cross-Session Memory | Customer preferences recalled |
| 5 | Loyalty Calculation | Discount breakdown returned |
| 6 | Browser Tool | Live webpage title retrieved |

Test logs and screenshots can be added to
`screenshots/` as supporting evidence.

---

## 🔐 Security Considerations

The project was designed for an educational AWS
sandbox environment.

Important production improvements include:

- Replace unauthenticated Gateway access with
  appropriate authentication and authorisation.
- Avoid hardcoded AWS credentials.
- Store configuration using environment variables.
- Apply least-privilege IAM permissions.
- Protect customer information.
- Monitor tool invocations and AWS costs.
- Validate refund operations before execution.

No AWS credentials, session tokens, or sensitive
customer information should be committed to GitHub.

---

## 📈 Future Improvements

Potential enhancements include:

1. Structured output validation using Pydantic.
2. Conversation summarisation for long sessions.
3. Improved authentication and access control.
4. Enhanced CloudWatch monitoring.
5. Automated testing and CI/CD deployment.
6. Customer-facing web application integration.
7. More advanced product recommendation capabilities.

---

## 🎓 Skills Demonstrated

This project demonstrates practical experience in:

- Agentic AI development
- AWS cloud architecture
- AI agent orchestration
- Model Context Protocol integration
- Retrieval-Augmented Generation
- Persistent conversational memory
- Serverless backend integration
- Sandboxed code execution
- AI system reliability
- Cloud security considerations

---

## 📚 Project Background

Developed as part of the Udacity AI engineering
learning programme.

The implementation follows a practical,
project-based approach to building intelligent
AI applications with AWS.

Starter project reference:

https://github.com/udacity/cd14763-project-starter

---

## 👤 Author

**Jameeli**

AI Engineering | Agentic AI | AWS Cloud | Python

GitHub:
https://github.com/Jameeli2

---

## 📄 License

This repository is distributed under the MIT License.

See the LICENSE file for details.
