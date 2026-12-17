
from agent.api_client import (
    StoreAPIClient,
    StoreAPIError,
)

from agent.tools import StoreTools

from agent.schemas import (
    Product,
    PriceAction,
    StatusAction,
    RestockAction,
    ProposedAction,
    VerificationResult,
)

from agent.policy import validate_action

from agent.verification import (
    verify_price_update,
    verify_status_update,
    verify_restock_order,
)


def get_expected_value(
    action: ProposedAction,
) -> float | str | int:

    if isinstance(action, PriceAction):
        return action.new_price

    if isinstance(action, StatusAction):
        return action.new_status

    if isinstance(action, RestockAction):
        return action.quantity

    raise ValueError("Unsupported action type.")


def failure_result(
    action: ProposedAction,
    message: str,
    attempts: int = 0,
) -> VerificationResult:

    return VerificationResult(
        success=False,
        product_id=action.product_id,
        action_type=action.action_type,
        expected_value=get_expected_value(action),
        actual_value=None,
        attempts=attempts,
        message=message,
    )


def execute_action(
    tools: StoreTools,
    action: ProposedAction,
    approved_product: Product,
) -> VerificationResult:
    """Revalidate and execute an approved action."""

    print(
        f"\n[Execution] Processing "
        f"{action.product_id}: {action.action_type}"
    )

    # Retrieve fresh data before performing any write.
    try:

        current_product = tools.get_product(
            action.product_id
        )

        current_orders = tools.get_restock_orders(
            product_id=action.product_id
        )

    except StoreAPIError as error:

        return failure_result(
            action,
            f"Pre-execution data retrieval failed: {error}",
        )

    # Reject actions if the approved product has changed.
    if (
        current_product.model_dump()
        != approved_product.model_dump()
    ):

        return failure_result(
            action,
            (
                "Product information changed after approval. "
                "A new analysis and approval are required."
            ),
        )

    # Revalidate deterministic business policies.
    policy_result = validate_action(
        action,
        [current_product],
        current_orders,
    )

    if not policy_result.allowed:

        print(
            f"[Execution Blocked] "
            f"{policy_result.reason}"
        )

        return failure_result(
            action,
            (
                "Pre-execution policy validation failed: "
                f"{policy_result.reason}"
            ),
        )

    print("[Execution] Fresh-data validation passed.")

    # Dispatch the approved action.
    try:

        if isinstance(action, PriceAction):

            return verify_price_update(
                tools,
                action,
            )

        if isinstance(action, StatusAction):

            return verify_status_update(
                tools,
                action,
            )

        if isinstance(action, RestockAction):

            return verify_restock_order(
                tools,
                action,
            )

        return failure_result(
            action,
            "Unsupported action type.",
        )

    except StoreAPIError as error:

        return failure_result(
            action,
            (
                "Execution or verification encountered "
                f"an API error: {error}. "
                "The final write outcome is uncertain. "
                "Inspect the store before retrying."
            ),
            attempts=1,
        )


def execute_approved_actions(
    approved_actions: list[ProposedAction],
    approved_products: list[Product],
) -> list[VerificationResult]:
    """Execute only actions supplied by the approval node."""

    results = []

    if not approved_actions:

        print("[Execution] No approved actions to execute.")

        return results

    product_map = {
        product.id: product
        for product in approved_products
    }

    print("\n" + "=" * 65)
    print("EXECUTING HUMAN-APPROVED ACTIONS")
    print("=" * 65)

    processed_products = set()

    with StoreAPIClient() as client:

        tools = StoreTools(client)

        for action in approved_actions:

            approved_product = product_map.get(
                action.product_id
            )

            if approved_product is None:

                result = failure_result(
                    action,
                    "Approved product snapshot not found.",
                )

            elif action.product_id in processed_products:

                result = failure_result(
                    action,
                    "Duplicate execution prevented.",
                )

            else:

                processed_products.add(
                    action.product_id
                )

                result = execute_action(
                    tools,
                    action,
                    approved_product,
                )

            results.append(result)

            if result.success:

                print(
                    f"[SUCCESS] {result.product_id}: "
                    f"{result.message}"
                )

            else:

                print(
                    f"[FAILED] {result.product_id}: "
                    f"{result.message}"
                )

    successful = sum(
        result.success for result in results
    )

    failed = len(results) - successful

    print("\n" + "=" * 65)
    print("EXECUTION SUMMARY")
    print("=" * 65)
    print(f"Approved actions: {len(approved_actions)}")
    print(f"Verified successful actions: {successful}")
    print(f"Failed or blocked actions: {failed}")
    print("=" * 65)

    return results
