
import pandas as pd

import math

from agent.schemas import (
    DailyMetric,
    Product,
    RestockOrder,
    ChangeEvent,
)


def percentage_change(
    previous: float,
    current: float,
) -> float | None:
    """Calculate percentage change between two values."""

    if previous == 0:
        return None

    return round(
        ((current - previous) / previous) * 100,
        2,
    )


def conversion_rate(
    orders: int,
    page_views: int,
) -> float:
    """Calculate order conversion rate as a percentage."""

    if page_views == 0:
        return 0.0

    return (orders / page_views) * 100


def summarize_period(df: pd.DataFrame) -> dict:
    """Calculate performance metrics for a given period."""

    days = int(df["date"].nunique())

    if days == 0:
        raise ValueError("No metrics available for this period.")

    revenue = float(df["revenue"].sum())
    views = int(df["page_views"].sum())
    orders = int(df["orders"].sum())
    carts = int(df["add_to_carts"].sum())

    return {
        "days": days,
        "total_revenue": round(revenue, 2),
        "total_page_views": views,
        "total_orders": orders,
        "total_add_to_carts": carts,
        "daily_revenue": round(revenue / days, 2),
        "daily_page_views": round(views / days, 2),
        "daily_orders": round(orders / days, 2),
        "conversion_rate_pct": round(
            conversion_rate(orders, views), 4
        ),
    }


def analyze_store_performance(
    metrics: list[DailyMetric],
) -> dict:
    """Compare baseline and recent store performance."""

    if not metrics:
        raise ValueError("No store metrics available.")

    df = pd.DataFrame(
        [metric.model_dump() for metric in metrics]
    )

    df["date"] = pd.to_datetime(df["date"])

    # Baseline period: November 1-19
    baseline = df[
        (df["date"] >= "2026-11-01")
        & (df["date"] <= "2026-11-19")
    ]

    # Recent period: November 21-30
    recent = df[
        (df["date"] >= "2026-11-21")
        & (df["date"] <= "2026-11-30")
    ]

    baseline_summary = summarize_period(baseline)
    recent_summary = summarize_period(recent)

    return {
        "baseline_period": "2026-11-01 to 2026-11-19",
        "recent_period": "2026-11-21 to 2026-11-30",
        "baseline": baseline_summary,
        "recent": recent_summary,
        "changes": {
            "daily_revenue_change_pct": percentage_change(
                baseline_summary["daily_revenue"],
                recent_summary["daily_revenue"],
            ),
            "daily_page_views_change_pct": percentage_change(
                baseline_summary["daily_page_views"],
                recent_summary["daily_page_views"],
            ),
            "daily_orders_change_pct": percentage_change(
                baseline_summary["daily_orders"],
                recent_summary["daily_orders"],
            ),
            "conversion_rate_change_pct": percentage_change(
                baseline_summary["conversion_rate_pct"],
                recent_summary["conversion_rate_pct"],
            ),
        },
    }

def analyze_product_performance(
    metrics: list[DailyMetric],
) -> list[dict]:
    """Analyze and rank products by daily revenue loss."""

    if not metrics:
        raise ValueError("No product metrics available.")

    df = pd.DataFrame(
        [metric.model_dump() for metric in metrics]
    )

    df["date"] = pd.to_datetime(df["date"])

    results = []

    for product_id, product_df in df.groupby("product_id"):

        baseline = product_df[
            (product_df["date"] >= "2026-11-01")
            & (product_df["date"] <= "2026-11-19")
        ]

        recent = product_df[
            (product_df["date"] >= "2026-11-21")
            & (product_df["date"] <= "2026-11-30")
        ]

        if baseline.empty or recent.empty:
            continue

        before = summarize_period(baseline)
        after = summarize_period(recent)

        daily_revenue_loss = round(
            before["daily_revenue"]
            - after["daily_revenue"],
            2,
        )

        results.append({
            "product_id": str(product_id),

            "baseline_daily_revenue":
                before["daily_revenue"],

            "recent_daily_revenue":
                after["daily_revenue"],

            "daily_revenue_loss":
                daily_revenue_loss,

            "revenue_change_pct": percentage_change(
                before["daily_revenue"],
                after["daily_revenue"],
            ),

            "baseline_daily_orders":
                before["daily_orders"],

            "recent_daily_orders":
                after["daily_orders"],

            "orders_change_pct": percentage_change(
                before["daily_orders"],
                after["daily_orders"],
            ),

            "baseline_daily_page_views":
                before["daily_page_views"],

            "recent_daily_page_views":
                after["daily_page_views"],

            "page_views_change_pct": percentage_change(
                before["daily_page_views"],
                after["daily_page_views"],
            ),

            "baseline_conversion_rate_pct":
                before["conversion_rate_pct"],

            "recent_conversion_rate_pct":
                after["conversion_rate_pct"],

            "conversion_rate_change_pct": percentage_change(
                before["conversion_rate_pct"],
                after["conversion_rate_pct"],
            ),
        })

    # Calculate net daily revenue loss across products
    total_daily_loss = sum(
        item["daily_revenue_loss"]
        for item in results
    )

    # Calculate each product's contribution
    for item in results:
        item["revenue_loss_contribution_pct"] = (
            round(
                item["daily_revenue_loss"]
                / total_daily_loss * 100,
                2,
            )
            if total_daily_loss > 0
            else None
        )

    # Rank products by highest daily revenue loss
    results.sort(
        key=lambda item: item["daily_revenue_loss"],
        reverse=True,
    )

    return results


def analyze_inventory_risks(
    products: list[Product],
    metrics: list[DailyMetric],
    restock_orders: list[RestockOrder],
    risk_threshold_days: int = 5,
    target_stock_days: int = 14,
) -> list[dict]:
    """Identify inventory risks and recommend restock quantities."""

    if not metrics:
        raise ValueError("No metrics available.")

    df = pd.DataFrame(
        [metric.model_dump() for metric in metrics]
    )

    results = []

    for product in products:

        product_metrics = df[
            df["product_id"] == product.id
        ]

        if product_metrics.empty:
            continue

        days = product_metrics["date"].nunique()

        avg_daily_orders = (
            float(product_metrics["orders"].sum()) / days
        )

        # Estimate remaining stock coverage
        days_remaining = (
            product.stock / avg_daily_orders
            if avg_daily_orders > 0
            else None
        )

        # Identify existing open restock orders
        open_orders = [
            order
            for order in restock_orders
            if order.product_id == product.id
            and order.status == "open"
        ]

        incoming_stock = sum(
            order.quantity for order in open_orders
        )

        # Calculate inventory required for target coverage
        target_stock = math.ceil(
            avg_daily_orders * target_stock_days
        )

        required_quantity = max(
            0,
            target_stock - product.stock - incoming_stock,
        )

        # Respect supplier limits
        recommended_quantity = min(
            required_quantity,
            product.supplier_max_restock,
        )

        # Determine inventory risk level
        if product.stock == 0:
            risk_level = "out_of_stock"

        elif (
            days_remaining is not None
            and days_remaining <= risk_threshold_days
        ):
            risk_level = "high"

        elif (
            days_remaining is not None
            and days_remaining <= 10
        ):
            risk_level = "medium"

        else:
            risk_level = "low"

        # Avoid duplicate restock recommendations
        requires_restock = (
            risk_level in ["out_of_stock", "high"]
            and product.status == "active"
            and avg_daily_orders > 0
            and not open_orders
            and recommended_quantity > 0
        )

        results.append({
            "product_id": product.id,
            "product_name": product.name,
            "status": product.status,
            "current_stock": product.stock,

            "avg_daily_orders": round(
                avg_daily_orders, 2
            ),

            "days_remaining": (
                round(days_remaining, 2)
                if days_remaining is not None
                else None
            ),

            "risk_level": risk_level,

            "open_restock_orders": len(open_orders),

            "open_restock_order_ids": [
                order.id for order in open_orders
            ],

            "incoming_stock": incoming_stock,

            "target_stock": target_stock,

            "supplier_max_restock":
                product.supplier_max_restock,

            "requires_restock": requires_restock,

            "recommended_restock_quantity": (
                recommended_quantity
                if requires_restock
                else 0
            ),

            "estimated_restock_cost": (
                round(
                    recommended_quantity
                    * product.unit_cost,
                    2,
                )
                if requires_restock
                else 0.0
            ),
        })

    # Prioritize products requiring immediate action
    results.sort(
        key=lambda item: (
            not item["requires_restock"],
            item["days_remaining"]
            if item["days_remaining"] is not None
            else float("inf"),
        )
    )

    return results

def analyze_change_events(
    products: list[Product],
    metrics: list[DailyMetric],
    change_history: list[ChangeEvent],
) -> list[dict]:
    """Identify potential root causes using historical changes."""

    if not metrics:
        raise ValueError("No metrics available.")

    df = pd.DataFrame(
        [metric.model_dump() for metric in metrics]
    )

    df["date"] = pd.to_datetime(df["date"])

    product_lookup = {
        product.id: product for product in products
    }

    results = []

    for event in change_history:

        product = product_lookup.get(event.product_id)

        if product is None:
            continue

        product_df = df[
            df["product_id"] == event.product_id
        ]

        if product_df.empty:
            continue

        event_date = pd.Timestamp(event.timestamp[:10])

        # Compare performance before and after the event
        before_df = product_df[
            product_df["date"] < event_date
        ]

        after_df = product_df[
            product_df["date"] >= event_date
        ]

        if before_df.empty or after_df.empty:
            continue

        before = summarize_period(before_df)
        after = summarize_period(after_df)

        orders_change = percentage_change(
            before["daily_orders"],
            after["daily_orders"],
        )

        revenue_change = percentage_change(
            before["daily_revenue"],
            after["daily_revenue"],
        )

        daily_revenue_loss = round(
            before["daily_revenue"]
            - after["daily_revenue"],
            2,
        )

        evidence = {
            "product_id": product.id,
            "product_name": product.name,
            "event_id": event.id,
            "event_date": str(event_date.date()),
            "actor": event.actor,
            "changed_field": event.field,
            "old_value": event.old_value,
            "new_value": event.new_value,
            "note": event.note,

            "before_days": before["days"],
            "after_days": after["days"],

            "before_daily_orders":
                before["daily_orders"],

            "after_daily_orders":
                after["daily_orders"],

            "orders_change_pct": orders_change,

            "before_daily_revenue":
                before["daily_revenue"],

            "after_daily_revenue":
                after["daily_revenue"],

            "revenue_change_pct": revenue_change,

            "daily_revenue_loss": daily_revenue_loss,

            "page_views_change_pct": percentage_change(
                before["daily_page_views"],
                after["daily_page_views"],
            ),

            "conversion_rate_change_pct": percentage_change(
                before["conversion_rate_pct"],
                after["conversion_rate_pct"],
            ),
        }

        # Detect problematic price increases
        if event.field == "price":

            old_price = float(event.old_value)
            new_price = float(event.new_value)

            price_change = percentage_change(
                old_price,
                new_price,
            )

            if (
                price_change is not None
                and price_change >= 20
                and orders_change is not None
                and orders_change <= -30
                and math.isclose(
                    product.price,
                    new_price,
                    abs_tol=0.005,
                )
            ):
                evidence.update({
                    "root_cause": "excessive_price_increase",
                    "severity": "high",
                    "price_change_pct": price_change,
                    "current_price": product.price,
                    "unit_cost": product.unit_cost,
                    "current_stock": product.stock,
                    "previous_price": old_price,
                    "recommended_action": "review_price_reversion",
                })

                results.append(evidence)

        # Detect problematic visibility changes
        elif event.field == "status":

            if (
                event.old_value == "active"
                and event.new_value == "hidden"
                and product.status == "hidden"
                and before["daily_orders"] > 0
                and after["total_orders"] == 0
            ):
                evidence.update({
                    "root_cause": "product_hidden",
                    "severity": "high",
                    "current_status": product.status,
                    "current_stock": product.stock,
                    "recommended_action": "restore_visibility",
                })

                results.append(evidence)

    # Rank root causes by estimated daily revenue loss
    results.sort(
        key=lambda item: item["daily_revenue_loss"],
        reverse=True,
    )

    return results
