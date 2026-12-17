from agent.tracing import (
    trace_event,
    get_tracer,
)
import json
import time

from langgraph.graph import StateGraph, START, END

from agent.state import AgentState
from agent.api_client import StoreAPIClient
from agent.tools import StoreTools
from agent.llm import get_llm
from agent.policy import validate_action
from agent.approval import request_approval
from agent.execution import execute_approved_actions

from agent.schemas import (
    AgentDiagnosis,
    PolicyResult,
    PriceAction,
    StatusAction,
    RestockAction,
)

from agent.prompts import (
    SYSTEM_PROMPT,
    build_analysis_prompt,
)

from agent.analysis import (
    analyze_store_performance,
    analyze_product_performance,
    analyze_inventory_risks,
    analyze_change_events,
)

from agent.validation import (
    validate_action_evidence,
    validate_diagnosis_metrics,
    build_verified_summary,
)


def collect_data(state: AgentState) -> dict:
    """Collect store data using typed read tools."""

    print("[Agent] Collecting store data...")

    with StoreAPIClient() as client:

        tools = StoreTools(client)

        products = tools.get_products()
        metrics = tools.get_metrics()
        change_history = tools.get_change_history()
        restock_orders = tools.get_restock_orders()

    print(f"[Agent] Products collected: {len(products)}")
    print(f"[Agent] Metrics collected: {len(metrics)}")
    print(f"[Agent] Change events: {len(change_history)}")
    print(f"[Agent] Restock orders: {len(restock_orders)}")

    return {
        "products": products,
        "metrics": metrics,
        "change_history": change_history,
        "restock_orders": restock_orders,
    }


def analyze_data(state: AgentState) -> dict:
    """Perform deterministic business analysis."""

    print("[Agent] Analyzing store performance...")

    store_analysis = analyze_store_performance(
        state["metrics"]
    )

    product_analysis = analyze_product_performance(
        state["metrics"]
    )

    inventory_analysis = analyze_inventory_risks(
        state["products"],
        state["metrics"],
        state["restock_orders"],
    )

    root_cause_analysis = analyze_change_events(
        state["products"],
        state["metrics"],
        state["change_history"],
    )

    print(
        "[Agent] Potential root causes:",
        len(root_cause_analysis),
    )

    print(
        "[Agent] Products requiring restock:",
        sum(
            item["requires_restock"]
            for item in inventory_analysis
        ),
    )

    return {
        "store_analysis": store_analysis,
        "product_analysis": product_analysis,
        "inventory_analysis": inventory_analysis,
        "root_cause_analysis": root_cause_analysis,
    }


def generate_diagnosis(state: AgentState) -> dict:
    """Generate structured diagnosis using the LLM."""

    print("[Agent] Generating AI diagnosis...")

    analysis_data = {
        "store_performance": state["store_analysis"],

        "product_performance":
            state["product_analysis"][:5],

        "inventory_risks": [
            item
            for item in state["inventory_analysis"]
            if item["risk_level"] in [
                "high",
                "out_of_stock",
            ]
        ],

        "root_causes": state["root_cause_analysis"],

        "products": [
            product.model_dump()
            for product in state["products"]
        ],
    }

    analysis_json = json.dumps(
        analysis_data,
        indent=2,
    )

    user_prompt = build_analysis_prompt(
        state["user_query"],
        analysis_json,
    )

    llm = get_llm()

    structured_llm = llm.with_structured_output(
        AgentDiagnosis,
        method="function_calling",
        include_raw=True,
    )

    start_time = time.perf_counter()

    result = structured_llm.invoke([
        ("system", SYSTEM_PROMPT),
        ("human", user_prompt),
    ])

    latency = round(
        time.perf_counter() - start_time,
        3,
    )

    if result["parsing_error"] is not None:

        raise ValueError(
            "Failed to parse structured LLM response: "
            f"{result['parsing_error']}"
        )

    diagnosis = result["parsed"]

    if diagnosis is None:

        raise ValueError(
            "The LLM did not return a valid diagnosis."
        )

    token_usage = (
        result["raw"].usage_metadata or {}
    )

    print(f"[Agent] LLM latency: {latency} seconds")

    print(
        "[Agent] Proposed actions:",
        len(diagnosis.proposed_actions),
    )

    return {
        "diagnosis": diagnosis,

        "proposed_actions":
            diagnosis.proposed_actions,

        "token_usage": token_usage,

        "trace_events": [
            *state.get("trace_events", []),
            {
                "event": "llm_diagnosis",
                "latency_seconds": latency,
                "token_usage": token_usage,
            },
        ],
    }


def validate_actions(state: AgentState) -> dict:
    """Validate evidence and deterministic business policies."""

    print("[Agent] Validating proposed actions...")

    allowed_actions = []
    blocked_actions = []
    policy_results = []

    trace_events = list(
        state.get("trace_events", [])
    )

    seen_products = set()

    warnings = validate_diagnosis_metrics(
        state["diagnosis"],
        state["store_analysis"],
    )

    for warning in warnings:

        print(f"[Validation Warning] {warning}")

    for action in state["proposed_actions"]:

        original_action = action.model_dump()

        evidence_result = validate_action_evidence(
            action,
            state["root_cause_analysis"],
            state["inventory_analysis"],
        )

        policy_result = validate_action(
            action,
            state["products"],
            state["restock_orders"],
        )

        if not evidence_result.allowed:

            result = evidence_result

        elif not policy_result.allowed:

            result = policy_result

        elif action.product_id in seen_products:

            result = PolicyResult(
                allowed=False,
                reason=(
                    "Duplicate or conflicting action "
                    "for the same product."
                ),
            )

        else:

            result = PolicyResult(
                allowed=True,
                reason=(
                    f"{evidence_result.reason} "
                    f"{policy_result.reason}"
                ),
            )

        policy_results.append(result)

        if result.allowed:

            # Replace LLM-generated reasons with
            # deterministic, evidence-grounded reasons.

            if isinstance(action, PriceAction):

                verified_reason = (
                    "Restore the previous price identified "
                    "in verified change history."
                )

            elif isinstance(action, StatusAction):

                verified_reason = (
                    "Restore visibility of a previously active "
                    "product identified in verified change history."
                )

            elif isinstance(action, RestockAction):

                verified_reason = (
                    "Prevent inventory shortage using the "
                    "verified restock recommendation."
                )

            else:

                verified_reason = (
                    "Verified corrective action."
                )

            action = action.model_copy(
                update={"reason": verified_reason}
            )

            allowed_actions.append(action)

            seen_products.add(action.product_id)

            print(
                f"[ALLOWED] {action.product_id}: "
                f"{action.action_type}"
            )

        else:

            blocked_actions.append(action)

            print(
                f"[BLOCKED] {action.product_id}: "
                f"{result.reason}"
            )

        trace_events.append({
            "event": "action_validation",
            "original_proposal": original_action,
            "action": action.model_dump(),
            "evidence_result": evidence_result.model_dump(),
            "policy_result": policy_result.model_dump(),
            "final_decision": result.model_dump(),
        })

    trace_events.append({
        "event": "diagnosis_metric_validation",
        "warnings": warnings,
    })

    print(
        f"[Agent] Allowed actions: {len(allowed_actions)}"
    )

    print(
        f"[Agent] Blocked actions: {len(blocked_actions)}"
    )

    return {
        "policy_results": policy_results,
        "allowed_actions": allowed_actions,
        "blocked_actions": blocked_actions,
        "trace_events": trace_events,
    }


def approve_actions(state: AgentState) -> dict:
    """Request human approval for validated actions."""

    print("[Agent] Requesting human approval...")

    verified_summary = build_verified_summary(
        state["store_analysis"],
        state["root_cause_analysis"],
        state["inventory_analysis"],
    )

    print("\n" + verified_summary)

    approved, rejected = request_approval(
        state["allowed_actions"],
        state["products"],
    )

    trace_events = list(
        state.get("trace_events", [])
    )

    for action in approved:

        trace_events.append({
            "event": "human_approval",
            "action": action.model_dump(),
            "decision": "approved",
        })

    for action in rejected:

        trace_events.append({
            "event": "human_approval",
            "action": action.model_dump(),
            "decision": "rejected",
        })

    return {
        "approved_actions": approved,
        "rejected_actions": rejected,
        "trace_events": trace_events,
    }


def execute_actions(state: AgentState) -> dict:
    """Execute and verify human-approved actions."""

    print("[Agent] Executing approved actions...")

    approved_actions = state.get(
        "approved_actions", []
    )

    verification_results = execute_approved_actions(
        approved_actions=approved_actions,
        approved_products=state["products"],
    )

    trace_events = list(
        state.get("trace_events", [])
    )

    for action, result in zip(
        approved_actions,
        verification_results,
    ):

        trace_events.append({
            "event": "action_execution",
            "action": action.model_dump(),
            "verification_result": result.model_dump(),
        })

    return {
        "verification_results": verification_results,
        "trace_events": trace_events,
    }


def generate_report(state: AgentState) -> dict:
    """Generate verified diagnosis and execution report."""

    print("[Agent] Generating final report...")

    verified_summary = build_verified_summary(
        state["store_analysis"],
        state["root_cause_analysis"],
        state["inventory_analysis"],
    )

    verification_results = state.get(
        "verification_results", []
    )

    successful = sum(
        result.success
        for result in verification_results
    )

    failed = len(verification_results) - successful

    attempted = sum(
        result.attempts > 0
        for result in verification_results
    )

    if not verification_results:

        execution_status = "no_approved_actions"

        message = (
            "No actions were approved. "
            "No store modifications were attempted."
        )

    elif failed == 0:

        execution_status = "success"

        message = (
            "All approved actions were executed "
            "and successfully verified."
        )

    elif successful == 0:

        execution_status = "failed"

        message = (
            "No approved action was successfully verified. "
            "Review execution results before retrying."
        )

    else:

        execution_status = "partial_success"

        message = (
            "Some approved actions succeeded, while "
            "others failed or were blocked."
        )

    policy_decisions = [
        {
            "action": action.model_dump(),
            "decision": result.model_dump(),
        }
        for action, result in zip(
            state["proposed_actions"],
            state["policy_results"],
        )
    ]

    report = {
        "run_id": state["run_id"],

        "user_query": state["user_query"],

        "verified_summary": verified_summary,

        "verified_store_performance":
            state["store_analysis"],

        "verified_root_causes":
            state["root_cause_analysis"],

        "verified_inventory_risks": [
            item
            for item in state["inventory_analysis"]
            if item["risk_level"] in (
                "high",
                "out_of_stock",
            )
        ],

        "policy_decisions": policy_decisions,

        "action_summary": {
            "proposed": len(state["proposed_actions"]),
            "allowed": len(state["allowed_actions"]),
            "blocked": len(state["blocked_actions"]),
            "approved": len(state["approved_actions"]),
            "rejected": len(state["rejected_actions"]),
            "execution_attempted": attempted,
            "verified_successful": successful,
            "failed_or_blocked": failed,
        },

        "approved_actions": [
            action.model_dump()
            for action in state["approved_actions"]
        ],

        "rejected_actions": [
            action.model_dump()
            for action in state["rejected_actions"]
        ],

        "blocked_actions": [
            action.model_dump()
            for action in state["blocked_actions"]
        ],

        "verification_results": [
            result.model_dump()
            for result in verification_results
        ],

        "token_usage": state.get("token_usage", {}),

        "execution_status": execution_status,

        "message": message,
    }

    return {
        "final_report": json.dumps(
            report,
            indent=2,
        )
    }


def traced_node(node_name, node_function):
    """Wrap a LangGraph node with structured tracing."""

    def wrapped(state: AgentState) -> dict:

        start_time = time.perf_counter()

        trace_event(
            "node_started",
            node=node_name,
        )

        previous_event_count = len(
            state.get("trace_events", [])
        )

        try:

            result = node_function(state)

            new_events = result.get(
                "trace_events", []
            )[previous_event_count:]

            for event in new_events:

                details = dict(event)

                event_name = details.pop("event")

                trace_event(
                    event_name,
                    node=node_name,
                    **details,
                )

            tracer = get_tracer()

            if (
                tracer is not None
                and "token_usage" in result
            ):

                tracer.set_token_usage(
                    result["token_usage"]
                )

            if node_name == "analyze_data":

                trace_event(
                    "deterministic_analysis",
                    store_performance=result[
                        "store_analysis"
                    ],
                    product_performance=result[
                        "product_analysis"
                    ],
                    inventory_risks=result[
                        "inventory_analysis"
                    ],
                    root_causes=result[
                        "root_cause_analysis"
                    ],
                )

            trace_event(
                "node_completed",
                node=node_name,
                latency_seconds=round(
                    time.perf_counter() - start_time,
                    3,
                ),
            )

            return result

        except BaseException as error:

            trace_event(
                "node_error",
                node=node_name,
                error_type=type(error).__name__,
                error=str(error),
                latency_seconds=round(
                    time.perf_counter() - start_time,
                    3,
                ),
            )

            raise

    return wrapped


def build_workflow():
    """Build and compile the traced agent workflow."""

    workflow = StateGraph(AgentState)

    nodes = {
        "collect_data": collect_data,
        "analyze_data": analyze_data,
        "generate_diagnosis": generate_diagnosis,
        "validate_actions": validate_actions,
        "approve_actions": approve_actions,
        "execute_actions": execute_actions,
        "generate_report": generate_report,
    }

    # Register all nodes with tracing enabled.

    for node_name, node_function in nodes.items():

        workflow.add_node(
            node_name,
            traced_node(
                node_name,
                node_function,
            ),
        )

    # Define workflow execution order.

    workflow.add_edge(
        START,
        "collect_data",
    )

    workflow.add_edge(
        "collect_data",
        "analyze_data",
    )

    workflow.add_edge(
        "analyze_data",
        "generate_diagnosis",
    )

    workflow.add_edge(
        "generate_diagnosis",
        "validate_actions",
    )

    workflow.add_edge(
        "validate_actions",
        "approve_actions",
    )

    workflow.add_edge(
        "approve_actions",
        "execute_actions",
    )

    workflow.add_edge(
        "execute_actions",
        "generate_report",
    )

    workflow.add_edge(
        "generate_report",
        END,
    )

    return workflow.compile()
