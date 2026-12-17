
from agent.schemas import (
    AgentDiagnosis,
    ProposedAction,
    PriceAction,
    StatusAction,
    RestockAction,
    PolicyResult,
)


def validate_action_evidence(
    action: ProposedAction,
    root_causes: list[dict],
    inventory_risks: list[dict],
) -> PolicyResult:
    """Check whether an action is supported by verified data."""

    if isinstance(action, PriceAction):

        for cause in root_causes:

            if (
                cause["product_id"] == action.product_id
                and cause["root_cause"]
                == "excessive_price_increase"
                and action.new_price == cause["previous_price"]
            ):
                return PolicyResult(
                    allowed=True,
                    reason="Price reversion supported by verified evidence.",
                )

    elif isinstance(action, StatusAction):

        for cause in root_causes:

            if (
                cause["product_id"] == action.product_id
                and cause["root_cause"] == "product_hidden"
                and action.new_status == "active"
            ):
                return PolicyResult(
                    allowed=True,
                    reason="Visibility restoration supported by verified evidence.",
                )

    elif isinstance(action, RestockAction):

        for risk in inventory_risks:

            if (
                risk["product_id"] == action.product_id
                and risk["requires_restock"]
                and action.quantity
                == risk["recommended_restock_quantity"]
            ):
                return PolicyResult(
                    allowed=True,
                    reason="Restock quantity supported by verified inventory analysis.",
                )

    return PolicyResult(
        allowed=False,
        reason="Proposed action is not supported by verified evidence.",
    )


def validate_diagnosis_metrics(
    diagnosis: AgentDiagnosis,
    store_analysis: dict,
) -> list[str]:
    """Identify discrepancies in structured LLM metrics."""

    changes = store_analysis["changes"]

    comparisons = {
        "revenue_change_pct": (
            diagnosis.revenue_change_pct,
            changes["daily_revenue_change_pct"],
        ),
        "page_views_change_pct": (
            diagnosis.page_views_change_pct,
            changes["daily_page_views_change_pct"],
        ),
        "orders_change_pct": (
            diagnosis.orders_change_pct,
            changes["daily_orders_change_pct"],
        ),
    }

    warnings = []

    for metric, (reported, verified) in comparisons.items():

        if verified is None or abs(reported - verified) > 0.01:

            warnings.append(
                f"{metric}: LLM reported {reported}, "
                f"verified value is {verified}."
            )

    return warnings


def build_verified_summary(
    store_analysis: dict,
    root_causes: list[dict],
    inventory_risks: list[dict],
) -> str:
    """Generate a summary using deterministic evidence only."""

    changes = store_analysis["changes"]

    lines = [
        "VERIFIED BUSINESS DIAGNOSIS",
        "",
        f"Baseline: {store_analysis['baseline_period']}",
        f"Recent: {store_analysis['recent_period']}",
        "",
        "Store performance:",
        (
            "Daily revenue change: "
            f"{changes['daily_revenue_change_pct']}%"
        ),
        (
            "Daily page views change: "
            f"{changes['daily_page_views_change_pct']}%"
        ),
        (
            "Daily orders change: "
            f"{changes['daily_orders_change_pct']}%"
        ),
        (
            "Relative conversion rate change: "
            f"{changes['conversion_rate_change_pct']}%"
        ),
        "",
        "Likely root causes:",
    ]

    for cause in root_causes:

        lines.append(
            f"- {cause['product_id']} "
            f"({cause['product_name']}): "
            f"{cause['root_cause']}. "
            f"Daily orders change: "
            f"{cause['orders_change_pct']}%. "
            f"Daily revenue loss: "
            f"${cause['daily_revenue_loss']:,.2f}."
        )

    if not root_causes:
        lines.append("- No matching root causes identified.")

    lines.extend([
        "",
        "Urgent inventory risks:",
    ])

    for risk in inventory_risks:

        if risk["risk_level"] not in (
            "high",
            "out_of_stock",
        ):
            continue

        lines.append(
            f"- {risk['product_id']} "
            f"({risk['product_name']}): "
            f"Stock={risk['current_stock']}, "
            f"days remaining={risk['days_remaining']}, "
            f"open orders={risk['open_restock_orders']}, "
            f"recommended restock="
            f"{risk['recommended_restock_quantity']} units."
        )

    return "\n".join(lines)
