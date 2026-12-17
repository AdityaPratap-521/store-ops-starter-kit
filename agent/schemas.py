
from typing import Literal

from pydantic import BaseModel, Field

# Reuse existing Mock Store API schemas
from store_api.models import (
    Product,
    DailyMetric,
    ChangeEvent,
    RestockOrder,
    PriceUpdateRequest,
    PriceUpdateResponse,
    StatusUpdateRequest,
    StatusUpdateResponse,
    CreateRestockRequest,
)


# Proposed price change
class PriceAction(BaseModel):
    action_type: Literal["update_price"] = "update_price"
    product_id: str
    new_price: float = Field(gt=0)
    reason: str = Field(min_length=1)


# Proposed product status change
class StatusAction(BaseModel):
    action_type: Literal["update_status"] = "update_status"
    product_id: str
    new_status: Literal["active", "hidden"]
    reason: str = Field(min_length=1)


# Proposed restock order
class RestockAction(BaseModel):
    action_type: Literal["create_restock"] = "create_restock"
    product_id: str
    quantity: int = Field(gt=0)
    reason: str = Field(min_length=1)


# Supported agent actions
ProposedAction = PriceAction | StatusAction | RestockAction


# Policy validation result
class PolicyResult(BaseModel):
    allowed: bool
    reason: str


# Write verification result
class VerificationResult(BaseModel):
    success: bool
    product_id: str
    action_type: str
    expected_value: float | str | int
    actual_value: float | str | int | None = None
    attempts: int = Field(ge=0)
    message: str


class RootCauseFinding(BaseModel):
    """A root cause identified by the AI agent."""

    product_id: str
    product_name: str

    root_cause: str

    severity: Literal["low", "medium", "high"]

    evidence: list[str]

    business_impact: str


class InventoryRiskFinding(BaseModel):
    """An inventory risk identified by the AI agent."""

    product_id: str
    product_name: str

    current_stock: int = Field(ge=0)

    avg_daily_orders: float = Field(ge=0)

    days_remaining: float | None = Field(ge=0)

    risk_level: Literal[
        "low",
        "medium",
        "high",
        "out_of_stock",
    ]

    existing_open_orders: int = Field(ge=0)

    recommended_action: str


class AgentDiagnosis(BaseModel):
    """Structured diagnosis and proposed corrective actions."""

    summary: str

    revenue_change_pct: float

    page_views_change_pct: float

    orders_change_pct: float

    root_causes: list[RootCauseFinding]

    inventory_risks: list[InventoryRiskFinding]

    proposed_actions: list[ProposedAction]

    additional_observations: list[str]
