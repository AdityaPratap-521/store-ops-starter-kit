from agent.policy import validate_action
import time
from decimal import Decimal

from agent.config import (
    PRICE_WRITE_RETRIES,
    STATUS_VERIFICATION_DELAY,
)

from agent.schemas import (
    PriceAction,
    StatusAction,
    RestockAction,
    VerificationResult,
)

from agent.tools import StoreTools



def verify_price_update(
    tools: StoreTools,
    action: PriceAction,
) -> VerificationResult:
    """Execute and verify a price update safely."""

    max_attempts = 1 + PRICE_WRITE_RETRIES

    actual_price = None

    original_product = tools.get_product(
        action.product_id
    )

    for attempt in range(1, max_attempts + 1):

        current_product = tools.get_product(
            action.product_id
        )

        if (
            current_product.model_dump()
            != original_product.model_dump()
        ):

            return VerificationResult(
                success=False,
                product_id=action.product_id,
                action_type=action.action_type,
                expected_value=action.new_price,
                actual_value=current_product.price,
                attempts=attempt - 1,
                message=(
                    "Product state changed before write. "
                    "New analysis and approval required."
                ),
            )

        policy_result = validate_action(
            action,
            [current_product],
            [],
        )

        if not policy_result.allowed:

            return VerificationResult(
                success=False,
                product_id=action.product_id,
                action_type=action.action_type,
                expected_value=action.new_price,
                actual_value=current_product.price,
                attempts=attempt - 1,
                message=(
                    "Price policy validation failed: "
                    + policy_result.reason
                ),
            )

        print(
            f"[Execution] Updating price for "
            f"{action.product_id}. "
            f"Attempt {attempt}/{max_attempts}"
        )

        response = tools._update_price(
            product_id=action.product_id,
            price=action.new_price,
            reason=action.reason,
        )

        print(
            f"[Execution] API accepted: "
            f"{response.accepted}"
        )

        product = tools.get_product(
            action.product_id
        )

        actual_price = product.price

        print(
            f"[Verification] Expected price: "
            f"${action.new_price:.2f}"
        )

        print(
            f"[Verification] Actual price: "
            f"${actual_price:.2f}"
        )

        if (
            Decimal(str(actual_price))
            == Decimal(str(action.new_price))
        ):

            return VerificationResult(
                success=True,
                product_id=action.product_id,
                action_type=action.action_type,
                expected_value=action.new_price,
                actual_value=actual_price,
                attempts=attempt,
                message=(
                    "Price update successfully verified."
                ),
            )

        if attempt < max_attempts:

            print(
                "[Verification] Silent price write "
                "failure detected. Retrying once..."
            )

    return VerificationResult(
        success=False,
        product_id=action.product_id,
        action_type=action.action_type,
        expected_value=action.new_price,
        actual_value=actual_price,
        attempts=max_attempts,
        message=(
            "Price update failed verification "
            "after the permitted retry."
        ),
    )



def verify_status_update(
    tools: StoreTools,
    action: StatusAction,
) -> VerificationResult:
    """Execute a status update and handle delayed visibility."""

    print(
        f"[Execution] Updating status for "
        f"{action.product_id}"
    )

    response = tools._update_status(
        product_id=action.product_id,
        status=action.new_status,
        reason=action.reason,
    )

    print(
        f"[Execution] API accepted: "
        f"{response.accepted}"
    )

    print(
        f"[Verification] Waiting "
        f"{STATUS_VERIFICATION_DELAY} seconds "
        "for status propagation..."
    )

    time.sleep(STATUS_VERIFICATION_DELAY)

    product = tools.get_product(
        action.product_id
    )

    actual_status = product.status

    success = (
        actual_status == action.new_status
    )

    return VerificationResult(
        success=success,
        product_id=action.product_id,
        action_type=action.action_type,
        expected_value=action.new_status,
        actual_value=actual_status,
        attempts=1,
        message=(
            "Status update successfully verified."
            if success
            else "Status update failed verification."
        ),
    )


def verify_restock_order(
    tools: StoreTools,
    action: RestockAction,
) -> VerificationResult:
    """Create a restock order and verify its persisted state."""

    print(
        f"[Execution] Creating restock order for "
        f"{action.product_id}"
    )

    created_order = tools._create_restock_order(
        product_id=action.product_id,
        quantity=action.quantity,
        reason=action.reason,
    )

    print(
        f"[Execution] Created order: "
        f"{created_order.id}"
    )

    # Read the product after the write.
    product = tools.get_product(
        action.product_id
    )

    # Verify the order through the read endpoint.
    orders = tools.get_restock_orders(
        product_id=action.product_id
    )

    matching_order = next(
        (
            order
            for order in orders
            if order.id == created_order.id
        ),
        None,
    )

    success = (
        matching_order is not None
        and matching_order.product_id
        == action.product_id
        and matching_order.quantity
        == action.quantity
        and matching_order.status == "open"
    )

    actual_quantity = (
        matching_order.quantity
        if matching_order is not None
        else None
    )

    return VerificationResult(
        success=success,
        product_id=action.product_id,
        action_type=action.action_type,
        expected_value=action.quantity,
        actual_value=actual_quantity,
        attempts=1,
        message=(
            f"Restock order {created_order.id} verified. "
            f"Current stock: {product.stock}."
            if success
            else "Restock order failed verification."
        ),
    )
