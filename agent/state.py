
from typing import TypedDict, Any

from agent.schemas import (
    Product,
    DailyMetric,
    ChangeEvent,
    RestockOrder,
    AgentDiagnosis,
    ProposedAction,
    PolicyResult,
    VerificationResult,
)


class AgentState(TypedDict, total=False):
    """Shared state for the store operations agent."""

    # User request
    user_query: str
    run_id: str

    # Raw store data
    products: list[Product]
    metrics: list[DailyMetric]
    change_history: list[ChangeEvent]
    restock_orders: list[RestockOrder]

    # Deterministic analysis
    store_analysis: dict[str, Any]
    product_analysis: list[dict[str, Any]]
    inventory_analysis: list[dict[str, Any]]
    root_cause_analysis: list[dict[str, Any]]

    # LLM diagnosis and proposals
    diagnosis: AgentDiagnosis
    proposed_actions: list[ProposedAction]

    # Policy validation
    policy_results: list[PolicyResult]
    allowed_actions: list[ProposedAction]
    blocked_actions: list[ProposedAction]

    # Human approval
    approved_actions: list[ProposedAction]
    rejected_actions: list[ProposedAction]

    # Execution and verification
    verification_results: list[VerificationResult]

    # Observability
    token_usage: dict[str, Any]
    trace_events: list[dict[str, Any]]

    # Error handling
    errors: list[str]

    # Final output
    final_report: str
