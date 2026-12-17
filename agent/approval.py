
from agent.schemas import (
    Product,
    PriceAction,
    StatusAction,
    RestockAction,
    ProposedAction,
)


def describe_action(
    action: ProposedAction,
    product: Product,
) -> str:
    """Generate a human-readable action description."""

    lines = [
        f"Product ID: {product.id}",
        f"Product Name: {product.name}",
        f"Action Type: {action.action_type}",
    ]

    if isinstance(action, PriceAction):

        lines.extend([
            f"Current Price: ${product.price:.2f}",
            f"Proposed Price: ${action.new_price:.2f}",
            f"Unit Cost: ${product.unit_cost:.2f}",
            f"Current Stock: {product.stock}",
        ])

    elif isinstance(action, StatusAction):

        lines.extend([
            f"Current Status: {product.status}",
            f"Proposed Status: {action.new_status}",
            f"Current Stock: {product.stock}",
        ])

    elif isinstance(action, RestockAction):

        estimated_cost = (
            action.quantity * product.unit_cost
        )

        lines.extend([
            f"Current Stock: {product.stock}",
            f"Restock Quantity: {action.quantity}",
            (
                "Supplier Maximum: "
                f"{product.supplier_max_restock}"
            ),
            f"Estimated Cost: ${estimated_cost:,.2f}",
        ])

    lines.append(f"Proposed Reason: {action.reason}")

    return "\n".join(lines)


def request_approval(
    actions: list[ProposedAction],
    products: list[Product],
) -> tuple[list[ProposedAction], list[ProposedAction]]:
    """Request explicit human approval for permitted actions."""

    approved_actions = []
    rejected_actions = []

    product_map = {
        product.id: product
        for product in products
    }

    print("\n" + "=" * 65)
    print("HUMAN APPROVAL REQUIRED")
    print("=" * 65)

    if not actions:
        print("No permitted actions require approval.")
        return approved_actions, rejected_actions

    print(f"Total actions awaiting approval: {len(actions)}")
    print("Type 'yes' to approve an action.")
    print("Any other response will reject the action.")
    print("No store changes occur during approval.")

    for index, action in enumerate(actions, start=1):

        product = product_map.get(action.product_id)

        if product is None:
            rejected_actions.append(action)
            print(f"Rejected: Unknown product {action.product_id}")
            continue

        print("\n" + "-" * 65)
        print(f"Action {index} of {len(actions)}")
        print("-" * 65)

        print(describe_action(action, product))

        try:
            response = input(
                "\nApprove this action? [yes/no]: "
            ).strip().lower()

        except (EOFError, KeyboardInterrupt):

            print("\nApproval session cancelled.")

            rejected_actions.extend(actions[index - 1:])

            # Cancel previously granted approvals too.
            rejected_actions.extend(approved_actions)
            approved_actions.clear()

            break

        if response == "yes":

            approved_actions.append(action)

            print("[APPROVED] Action authorized.")

        else:

            rejected_actions.append(action)

            print("[REJECTED] Action will not be executed.")

    print("\n" + "=" * 65)
    print("APPROVAL SUMMARY")
    print("=" * 65)
    print(f"Approved actions: {len(approved_actions)}")
    print(f"Rejected actions: {len(rejected_actions)}")
    print("=" * 65)

    return approved_actions, rejected_actions
