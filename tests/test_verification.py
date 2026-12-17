
import pytest

from agent.api_client import StoreAPIClient
from agent.tools import StoreTools

from agent.schemas import (
    PriceAction,
    StatusAction,
    RestockAction,
)

from agent.policy import validate_action

from agent.verification import (
    verify_price_update,
    verify_status_update,
    verify_restock_order,
)


DEFAULT_FAULTS = {
    "rate_limit_every": 7,
    "silent_price_fail_mode": "first_write",
    "status_lag_seconds": 2.0,
}


@pytest.fixture
def store():
    """Reset the simulated store before and after each test."""

    with StoreAPIClient() as client:

        client.post("/admin/reset")

        try:

            client.post(
                "/admin/faults",
                DEFAULT_FAULTS,
            )

            tools = StoreTools(client)

            yield client, tools

        finally:

            client.post("/admin/reset")

            client.post(
                "/admin/faults",
                DEFAULT_FAULTS,
            )


def assert_policy_allowed(tools, action):
    """Check business policies before executing a test write."""

    product = tools.get_product(
        action.product_id
    )

    orders = tools.get_restock_orders(
        product_id=action.product_id
    )

    decision = validate_action(
        action,
        [product],
        orders,
    )

    assert decision.allowed, decision.reason


def test_silent_price_failure_recovery(store):
    """The first write fails silently, but the retry succeeds."""

    client, tools = store

    client.post(
        "/admin/faults",
        {"silent_price_fail_mode": "first_write"},
    )

    product = tools.get_product("SKU-001")

    assert product.price == 139.0

    action = PriceAction(
        product_id="SKU-001",
        new_price=99.0,
        reason="Test silent price failure recovery.",
    )

    assert_policy_allowed(tools, action)

    result = verify_price_update(
        tools,
        action,
    )

    assert result.success is True

    assert result.attempts == 2

    assert result.expected_value == 99.0

    assert result.actual_value == 99.0

    updated_product = tools.get_product(
        "SKU-001"
    )

    assert updated_product.price == 99.0


def test_persistent_price_failure(store):
    """Persistent silent failures must never report success."""

    client, tools = store

    client.post(
        "/admin/faults",
        {"silent_price_fail_mode": "always"},
    )

    action = PriceAction(
        product_id="SKU-001",
        new_price=99.0,
        reason="Test persistent silent failure.",
    )

    assert_policy_allowed(tools, action)

    result = verify_price_update(
        tools,
        action,
    )

    assert result.success is False

    assert result.attempts == 2

    assert result.expected_value == 99.0

    assert result.actual_value == 139.0

    assert "failed" in result.message.lower()

    product = tools.get_product("SKU-001")

    assert product.price == 139.0


def test_price_update_without_silent_failure(store):
    """A normal price update should succeed immediately."""

    client, tools = store

    client.post(
        "/admin/faults",
        {"silent_price_fail_mode": "off"},
    )

    action = PriceAction(
        product_id="SKU-001",
        new_price=99.0,
        reason="Test normal price update.",
    )

    assert_policy_allowed(tools, action)

    result = verify_price_update(
        tools,
        action,
    )

    assert result.success is True

    assert result.attempts == 1

    assert result.actual_value == 99.0

    product = tools.get_product("SKU-001")

    assert product.price == 99.0


def test_delayed_status_update(store):
    """Status changes must be verified after propagation."""

    client, tools = store

    client.post(
        "/admin/faults",
        {"status_lag_seconds": 2.0},
    )

    product = tools.get_product("SKU-014")

    assert product.status == "hidden"

    action = StatusAction(
        product_id="SKU-014",
        new_status="active",
        reason="Test delayed status update.",
    )

    assert_policy_allowed(tools, action)

    result = verify_status_update(
        tools,
        action,
    )

    assert result.success is True

    assert result.attempts == 1

    assert result.expected_value == "active"

    assert result.actual_value == "active"

    updated_product = tools.get_product(
        "SKU-014"
    )

    assert updated_product.status == "active"


def test_restock_order_verification(store):
    """Verify the created restock order using a read-back."""

    client, tools = store

    product_before = tools.get_product(
        "SKU-008"
    )

    existing_orders = tools.get_restock_orders(
        product_id="SKU-008",
        status="open",
    )

    assert len(existing_orders) == 0

    action = RestockAction(
        product_id="SKU-008",
        quantity=381,
        reason="Test restock order verification.",
    )

    assert_policy_allowed(tools, action)

    result = verify_restock_order(
        tools,
        action,
    )

    assert result.success is True

    assert result.attempts == 1

    assert result.expected_value == 381

    assert result.actual_value == 381

    orders = tools.get_restock_orders(
        product_id="SKU-008",
        status="open",
    )

    assert len(orders) == 1

    assert orders[0].product_id == "SKU-008"

    assert orders[0].quantity == 381

    assert orders[0].status == "open"

    product_after = tools.get_product(
        "SKU-008"
    )

    # Creating a restock order does not immediately
    # increase physical inventory.

    assert product_after.stock == product_before.stock
