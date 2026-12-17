
# StoreOps AI – Agentic Store Operations Assistant

An Agentic AI system developed for the Express Analytics
Agentic Systems take-home assignment.

The system investigates e-commerce revenue declines,
identifies likely root causes and inventory risks,
proposes corrective actions, enforces deterministic
business policies, obtains explicit human approval,
and verifies every executed action.

**Developed by:** Aditya Pratap

## 1. Key Features

- LangGraph-based agentic workflow
- Groq LLM integration with structured outputs
- Typed API tools using Pydantic
- Deterministic business analysis using Pandas
- Revenue and conversion analysis
- Product-level root cause identification
- Inventory risk assessment
- Deterministic business policy enforcement
- Explicit human-in-the-loop approval
- HTTP 429 retry with exponential backoff
- Silent write failure detection and recovery
- Read-back verification of executed actions
- Structured JSON execution traces
- LLM token usage and latency tracking
- 53 automated pytest test cases

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core application development |
| LangGraph | Agent workflow orchestration |
| Groq | LLM inference |
| GPT-OSS-120B | Reasoning and action proposals |
| FastAPI | Simulated Store API |
| Pydantic | Typed schemas and validation |
| Pandas | Deterministic business calculations |
| HTTPX | API communication |
| Pytest | Automated testing |
| Python-dotenv | Environment configuration |

## 3. System Architecture

```mermaid
flowchart TD
    A[User Request] --> B[Collect Store Data]
    B --> C[Deterministic Analysis]
    C --> D[LLM Diagnosis and Action Proposals]
    D --> E[Evidence and Policy Validation]
    E --> F[Human Approval]
    F --> G[Approved Actions Only]
    G --> H[Fresh State and Policy Validation]
    H --> I[Execute Actions]
    I --> J[Read-back Verification]
    J --> K[Final Report]
    B -.-> L[Structured JSON Trace]
    D -.-> L
    E -.-> L
    F -.-> L
    I -.-> L
    J -.-> L
    K -.-> L
```

The LLM is responsible for reasoning over verified
business evidence and proposing structured actions.

Numerical calculations, business policy decisions,
approval handling, API execution and verification
are performed by deterministic Python code.

The LLM does not directly execute write operations.

## 4. Project Structure

```text
store-ops-starter-kit/
├── agent/
│   ├── __init__.py
│   ├── analysis.py
│   ├── api_client.py
│   ├── approval.py
│   ├── config.py
│   ├── execution.py
│   ├── llm.py
│   ├── main.py
│   ├── policy.py
│   ├── prompts.py
│   ├── schemas.py
│   ├── state.py
│   ├── tools.py
│   ├── tracing.py
│   ├── validation.py
│   ├── verification.py
│   └── workflow.py
├── store_api/
├── tests/
│   ├── test_store_api.py
│   ├── test_analysis.py
│   ├── test_approval.py
│   ├── test_policy.py
│   └── test_verification.py
├── examples/
│   └── successful_run.json
├── traces/
├── .env.example
├── .gitignore
├── pyproject.toml
├── uv.lock
├── ASSIGNMENT.md
├── ASSIGNMENT_INTERN.md
└── README.md
```

The `store_api/` directory contains the original
simulated e-commerce API provided in the starter kit.

The `agent/` directory contains the implemented
Agentic AI solution.

The `traces/` directory is generated at runtime
and excluded from Git.

## 5. Installation and Setup

### Prerequisites

- Python 3.13 recommended (tested with Python 3.13.9)
- Git
- Groq API key for LLM-powered agent runs
- Internet connectivity for LLM inference

### Clone the repository

```bash
git clone https://github.com/AdityaPratap-521/store-ops-starter-kit.git
cd store-ops-starter-kit
```

### Create a virtual environment

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux/macOS:

```bash
source .venv/bin/activate
```

### Install dependencies

```bash
python -m pip install -e ".[dev]"
```

### Configure environment variables

Create a `.env` file using `.env.example`.

Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Linux/macOS:

```bash
cp .env.example .env
```

Configure the following variables:

```env
STORE_API_URL=http://127.0.0.1:8100
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
```

A Groq API key can be obtained from:

https://console.groq.com/keys

Never commit the actual `.env` file or API credentials.

## 6. Running the Application

### Terminal 1 – Start the Store API

```bash
store-api
```

The API runs at:

http://127.0.0.1:8100

Swagger documentation:

http://127.0.0.1:8100/docs

Health endpoint:

http://127.0.0.1:8100/health

### Terminal 2 – Run the agent

Activate the virtual environment and execute:

```bash
python -m agent.main
```

Alternatively:

```bash
store-agent
```

A custom investigation query can also be supplied:

```bash
python -m agent.main --query "Investigate the recent revenue decline, identify urgent inventory risks and recommend safe corrective actions."
```

The agent collects store data, performs deterministic
analysis, generates a diagnosis and proposes actions.

Each permitted action requires explicit human approval.

Enter `yes` to approve an action or `no` to reject it.

Any response other than an explicit `yes`
is treated as rejection.

## 7. Store API Tools

### Read operations

| Method | Endpoint | Purpose |
|---|---|---|
| GET | /products | Retrieve product information |
| GET | /products/{id} | Retrieve a specific product |
| GET | /metrics | Retrieve business metrics |
| GET | /change-history | Retrieve historical changes |
| GET | /restock-orders | Retrieve restock orders |

### Write operations

| Method | Endpoint | Purpose |
|---|---|---|
| PATCH | /products/{id}/price | Update product price |
| PATCH | /products/{id}/status | Update product visibility |
| POST | /restock-orders | Create a restock order |

Write operations are controlled by the execution layer
and are not directly accessible to the LLM.

## 8. Business Diagnosis

The deterministic analysis compares average daily
performance across the following periods:

- Baseline: November 1–19, 2026
- Recent: November 21–30, 2026

November 20 is excluded from the aggregate comparison
as the transition date of a major price change.

Daily averages are used because the two periods
contain different numbers of days.

### Store-level findings

| Metric | Baseline | Recent | Change |
|---|---:|---:|---:|
| Daily revenue | 16,225.37 | 13,173.40 | -18.81% |
| Daily page views | 3,924.58 | 3,865.00 | -1.52% |
| Daily orders | 242.32 | 197.50 | -18.50% |
| Conversion rate | 6.1743% | 5.1100% | -17.24% |

The revenue decline is associated primarily with
reduced orders and conversion rather than a
substantial decline in overall traffic.

### Root Cause 1 – Excessive Price Increase

**SKU-001: AeroPod Pro Wireless Earbuds**

- Previous price: 99
- Current price: 139
- Price increase: 40.40%
- Average daily orders: 32.05 to 7.00
- Order decline: 78.16%
- Average daily revenue loss: 2,200.21

The price increase coincides with a substantial
decline in orders despite relatively stable
product traffic.

Recommended action:

Restore the previous price of 99, subject to
policy validation and human approval.

### Root Cause 2 – Hidden Product

**SKU-014: ErgoStand Aluminum Laptop Riser**

- Previous status: active
- Current status: hidden
- Available inventory: 240 units
- Previous average daily orders: 30.05
- Subsequent daily orders: 0
- Average daily revenue loss: 1,742.76

Recommended action:

Restore the product's active status.

Root-cause figures use event-specific before-and-after
periods. They should not be directly summed to
reconcile the store-level revenue comparison.

### Urgent Inventory Risk

**SKU-008: Luma Desk Lamp Pro**

- Current stock: 105 units
- Average daily orders: 34.67
- Estimated inventory coverage: 3.03 days
- Existing open restock orders: 0
- Recommended restock quantity: 381 units
- Estimated restock cost: 10,668

The recommendation targets approximately 14 days
of inventory coverage while respecting supplier limits.

### Duplicate Restock Prevention

**SKU-019: Braided USB-C Cable 2m**

- Current stock: 0
- Existing open restock orders: 1
- Incoming inventory: 300 units

No additional restock order is recommended because
an existing open order already addresses the shortage.

## 9. Business Policy Enforcement

The following deterministic policies are enforced
before write operations:

| Policy | Behavior |
|---|---|
| Price below unit cost | Block |
| Price change exceeding 30% | Block |
| Discount on out-of-stock product | Block |
| Invalid price precision | Block |
| Unchanged price or status | Block |
| Restock exceeding supplier limit | Block |
| Duplicate open restock order | Block |
| Unknown product | Block |
| Unsupported action | Block |
| Action unsupported by verified evidence | Block |
| Missing human approval | Do not execute |

The execution layer also retrieves fresh product
information and revalidates applicable policies
before executing approved actions.

If the approved product snapshot has changed,
execution is blocked and new approval is required.

## 10. Human-in-the-Loop Approval

The approval interface displays:

- Product ID and name
- Proposed action
- Current and proposed values
- Supporting business reason
- Relevant inventory or cost information

Only explicitly approved actions are executed.

Rejected actions do not reach the write API.

Interrupted approval sessions cancel all pending
approvals before execution.

## 11. Fault Handling and Verification

### HTTP 429 Rate Limiting

The API client handles rate-limit responses using
bounded exponential backoff and respects the
Retry-After response header.

### Silent Price Write Failures

An accepted API response is not considered
sufficient evidence of a successful write.

After each price update, the agent retrieves
the product and compares its actual price
with the requested price.

If the first write fails silently, the agent
revalidates product state and business policies
before retrying once.

If the retry also fails, the agent reports
a verification failure rather than claiming success.

### Delayed Status Updates

The agent waits for the simulated propagation
delay before retrieving and verifying product status.

### Restock Verification

The agent retrieves restock orders and verifies:

- Created order ID
- Product ID
- Requested quantity
- Open order status

Creating a restock order does not immediately
increase physical inventory.

### Uncertain API Outcomes

Unexpected API errors are reported without
blindly repeating potentially successful writes.

## 12. Example Execution

A successful execution against the original
seed dataset produced the following results:

| Product | Approved Action | Verified Result | Attempts |
|---|---|---|---:|
| SKU-001 | Restore price to 99 | Price confirmed at 99 | 2 |
| SKU-014 | Restore active status | Status confirmed active | 1 |
| SKU-008 | Restock 381 units | Open order verified | 1 |

The first SKU-001 price write failed silently.
The agent detected the mismatch and successfully
verified the permitted retry.

Example execution summary:

```json
{
  "execution_status": "success",
  "action_summary": {
    "proposed": 3,
    "allowed": 3,
    "blocked": 0,
    "approved": 3,
    "rejected": 0,
    "execution_attempted": 3,
    "verified_successful": 3,
    "failed_or_blocked": 0
  }
}
```

LLM-generated proposals may vary between runs.
All proposals remain subject to deterministic
evidence validation, policy checks and approval.

## 13. Structured Execution Tracing

Each agent run generates a JSON trace:

```text
traces/run_<run_id>.json
```

The trace records:

- Unique run identifier
- User investigation query
- Workflow node execution
- API request inputs and responses
- Rate-limit retries
- Deterministic analysis results
- Proposed actions
- Evidence and policy decisions
- Human approval decisions
- Execution and verification results
- LLM token usage
- API and workflow latency
- Final execution status
- Error details when applicable

These traces support debugging, auditing and
reproducibility of agent behavior.
### Example Execution Trace

A real successful execution trace is available at:

[View Example Execution Trace](examples/successful_run.json)

The example demonstrates business diagnosis, policy validation,
human approval, HTTP 429 handling, silent price failure recovery,
read-back verification, and successful execution of three actions.

## 14. Automated Testing

Start the local Store API before running the tests.

```bash
pytest -v
```

For a concise summary:

```bash
pytest -q
```

### Test Coverage

| Test Module | Test Cases |
|---|---:|
| Original Store API tests | 6 |
| Business policy tests | 17 |
| Write verification tests | 5 |
| Deterministic analysis tests | 12 |
| Human approval tests | 13 |
| Total | 53 |

Verified test result:

```text
53 passed
```

The automated tests do not require a Groq API key
or consume LLM tokens.

Integration tests use the simulated Store API's
administrative reset and fault injection endpoints.

Run integration tests only against the local
simulated API because they reset store state.

## 15. Resetting the Store

To reproduce the original investigation,
reset the simulated store before a new run.

Windows PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8100/admin/reset"
```

Restore default fault settings:

```powershell
Invoke-RestMethod -Method Post -Uri "http://127.0.0.1:8100/admin/faults" -ContentType "application/json" -Body '{"rate_limit_every":7,"silent_price_fail_mode":"first_write","status_lag_seconds":2.0}'
```

Administrative endpoints are intended only for
the simulated development and testing environment.

## 16. Design Decisions

### LangGraph

LangGraph provides explicit workflow stages,
structured state management and clear separation
between analysis, reasoning, approval and execution.

### Deterministic Calculations

Business metrics are calculated in Python using
Pandas rather than relying on LLM arithmetic.

### Structured LLM Outputs

Pydantic schemas constrain LLM-generated diagnoses
and action proposals to expected data structures.

### Evidence-Based Actions

Proposed actions must match verified business
findings before they can proceed to approval.

### Human Approval

Explicit approval reduces the risk of unintended
or unauthorized store modifications.

### Read-back Verification

API acceptance alone does not guarantee that
a requested change has been applied.

Read-back verification provides independent
confirmation of the actual store state.

### Local JSON Tracing

JSON traces provide lightweight observability
without requiring additional monitoring infrastructure.

## 17. Limitations and Future Improvements

- The analysis periods are configured for the
  provided November 2026 dataset.
- Root-cause detection uses deterministic heuristics
  and historical associations rather than formal
  causal inference.
- Inventory recommendations use historical average
  demand and a configurable stock coverage target.
- Conversion rate is represented as zero when
  page views are zero.
- Product snapshot validation reduces stale-state
  risks but does not provide atomic concurrency control.
- The CLI approval workflow is designed for a
  single interactive operator.
- JSON traces are stored locally rather than in
  a centralized observability platform.
- Python 3.13.9 was used for development and testing.

Future improvements could include:

- Dynamic analysis windows
- Demand forecasting and seasonality modeling
- Persistent workflow checkpoints
- Authenticated approval interfaces
- Idempotency keys and transactional writes
- Centralized observability using OpenTelemetry
- Automated LLM evaluation and regression testing
- Docker-based deployment and CI/CD pipelines

## 18. Author

Aditya Pratap

B.Tech – Computer Science and Engineering
Sir M. Visvesvaraya Institute of Technology, VTU

GitHub: https://github.com/AdityaPratap-521

Developed as part of the Express Analytics
Agentic Systems take-home assignment.
