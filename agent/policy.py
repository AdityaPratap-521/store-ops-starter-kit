
from decimal import Decimal

from agent.schemas import (
    Product,
    RestockOrder,
    PriceAction,
    StatusAction,
    RestockAction,
    ProposedAction,
    PolicyResult,
)


MAX_PRICE_CHANGE_PCT = Decimal("30")


def validate_price_action(
    action: PriceAction,
    product: Product,
) -> PolicyResult:
    """Validate a proposed price update."""

    current_price = Decimal(str(product.price))
    new_price = Decimal(str(action.new_price))
    unit_cost = Decimal(str(product.unit_cost))

    # Rule 1: Reject invalid prices
    if not new_price.is_finite() or new_price <= 0:
        return PolicyResult(
            allowed=False,
            reason="New price must be finite and positive.",
        )

    if current_price <= 0:
        return PolicyResult(
            allowed=False,
            reason="Current product price is invalid.",
        )

    # Reject prices with unsupported decimal precision
    if new_price != new_price.quantize(Decimal("0.01")):
        return PolicyResult(
            allowed=False,
            reason="Price must have at most two decimal places.",
        )

    # Rule 2: Price must not be below unit cost
    if new_price < unit_cost:
        return PolicyResult(
            allowed=False,
            reason=(
                f"New price {new_price} is below "
                f"unit cost {unit_cost}."
            ),
        )

    # Rule 3: Maximum price change is 30%
    price_change_pct = (
        abs(new_price - current_price)
        / current_price
    ) * 100

    if price_change_pct > MAX_PRICE_CHANGE_PCT:
        return PolicyResult(
            allowed=False,
            reason=(
                f"Price change of {price_change_pct:.2f}% "
                "exceeds the maximum allowed limit of 30%."
            ),
        )

    # Rule 4: No discounts for out-of-stock products
    if product.stock == 0 and new_price < current_price:
        return PolicyResult(
            allowed=False,
            reason="Cannot discount an out-of-stock product.",
        )

    # Prevent unnecessary writes
    if new_price == current_price:
        return PolicyResult(
            allowed=False,
            reason="Product already has the proposed price.",
        )

    return PolicyResult(
        allowed=True,
        reason=(
            "Price update satisfies all policies. "
            f"Price change: {price_change_pct:.2f}%."
        ),
    )


def validate_status_action(
    action: StatusAction,
    product: Product,
) -> PolicyResult:
    """Validate a proposed product status update."""

    if action.new_status == product.status:
        return PolicyResult(
            allowed=False,
            reason="Product already has the proposed status.",
        )

    return PolicyResult(
        allowed=True,
        reason="Status update satisfies all policies.",
    )


def validate_restock_action(
    action: RestockAction,
    product: Product,
    restock_orders: list[RestockOrder],
) -> PolicyResult:
    """Validate a proposed restock order."""

    # Rule 1: Quantity must be positive
    if action.quantity <= 0:
        return PolicyResult(
            allowed=False,
            reason="Restock quantity must be positive.",
        )

    # Rule 2: Respect supplier limit
    if action.quantity > product.supplier_max_restock:
        return PolicyResult(
            allowed=False,
            reason=(
                f"Requested quantity {action.quantity} "
                "exceeds supplier limit of "
                f"{product.supplier_max_restock}."
            ),
        )

    # Rule 3: Prevent duplicate open restock orders
    open_orders = [
        order
        for order in restock_orders
        if order.product_id == product.id
        and order.status == "open"
    ]

    if open_orders:
        order_ids = ", ".join(
            order.id for order in open_orders
        )

        return PolicyResult(
            allowed=False,
            reason=(
                "Product already has open restock "
                f"order(s): {order_ids}."
            ),
        )

    return PolicyResult(
        allowed=True,
        reason="Restock order satisfies all policies.",
    )


def validate_action(
    action: ProposedAction,
    products: list[Product],
    restock_orders: list[RestockOrder],
) -> PolicyResult:
    """Validate an action using deterministic policies."""

    product = next(
        (
            item
            for item in products
            if item.id == action.product_id
        ),
        None,
    )

    if product is None:
        return PolicyResult(
            allowed=False,
            reason=(
                f"Product {action.product_id} does not exist."
            ),
        )

    if isinstance(action, PriceAction):
        return validate_price_action(action, product)

    if isinstance(action, StatusAction):
        return validate_status_action(action, product)

    if isinstance(action, RestockAction):
        return validate_restock_action(
            action,
            product,
            restock_orders,
        )

    return PolicyResult(
        allowed=False,
        reason="Unsupported action type.",
    )
