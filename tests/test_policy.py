
import pytest

from agent.schemas import (
    Product,
    PriceAction,
    StatusAction,
    RestockAction,
    RestockOrder,
)

from agent.policy import validate_action


@pytest.fixture
def product():
    """Create a deterministic test product."""

    return Product(
        id="SKU-TEST",
        name="Test Product",
        category="audio",
        price=100.0,
        unit_cost=40.0,
        stock=50,
        status="active",
        supplier_max_restock=400,
    )


@pytest.mark.parametrize(
    "new_price",
    [30.0, 39.99],
)
def test_price_below_unit_cost_blocked(
    product,
    new_price,
):

    action = PriceAction(
        product_id=product.id,
        new_price=new_price,
        reason="Test below-cost price.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is False


@pytest.mark.parametrize(
    "new_price",
    [69.99, 130.01, 150.0],
)
def test_price_change_above_30_percent_blocked(
    product,
    new_price,
):

    action = PriceAction(
        product_id=product.id,
        new_price=new_price,
        reason="Test excessive price change.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is False


def test_out_of_stock_discount_blocked(product):

    product = product.model_copy(
        update={"stock": 0}
    )

    action = PriceAction(
        product_id=product.id,
        new_price=90.0,
        reason="Test out-of-stock discount.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is False


@pytest.mark.parametrize(
    "new_price",
    [70.0, 90.0, 110.0, 130.0],
)
def test_valid_price_change_allowed(
    product,
    new_price,
):

    action = PriceAction(
        product_id=product.id,
        new_price=new_price,
        reason="Test valid price change.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is True


def test_unchanged_price_blocked(product):

    action = PriceAction(
        product_id=product.id,
        new_price=100.0,
        reason="Test unchanged price.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is False


def test_valid_status_change_allowed(product):

    product = product.model_copy(
        update={"status": "hidden"}
    )

    action = StatusAction(
        product_id=product.id,
        new_status="active",
        reason="Restore product visibility.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is True


def test_unchanged_status_blocked(product):

    action = StatusAction(
        product_id=product.id,
        new_status="active",
        reason="Test unchanged status.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is False


def test_restock_above_supplier_limit_blocked(
    product,
):

    action = RestockAction(
        product_id=product.id,
        quantity=401,
        reason="Test excessive restock quantity.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is False


def test_valid_restock_allowed(product):

    action = RestockAction(
        product_id=product.id,
        quantity=200,
        reason="Test valid restock quantity.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is True


def test_duplicate_restock_blocked(product):

    existing_order = RestockOrder(
        id="RO-TEST",
        product_id=product.id,
        quantity=100,
        unit_cost=40.0,
        total_cost=4000.0,
        status="open",
        created_at="2026-11-30T10:00:00",
        reason="Existing restock order.",
    )

    action = RestockAction(
        product_id=product.id,
        quantity=200,
        reason="Test duplicate restock.",
    )

    result = validate_action(
        action,
        [product],
        [existing_order],
    )

    assert result.allowed is False


def test_unknown_product_blocked(product):

    action = PriceAction(
        product_id="SKU-UNKNOWN",
        new_price=90.0,
        reason="Test unknown product.",
    )

    result = validate_action(
        action,
        [product],
        [],
    )

    assert result.allowed is False
