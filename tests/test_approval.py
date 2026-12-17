
import pytest

from agent.schemas import (
    Product,
    PriceAction,
    StatusAction,
)

from agent.approval import request_approval

from agent.execution import execute_approved_actions


@pytest.fixture
def products():
    """Create deterministic products for approval tests."""

    return [
        Product(
            id="SKU-001",
            name="Test Earbuds",
            category="audio",
            price=139.0,
            unit_cost=42.0,
            stock=310,
            status="active",
            supplier_max_restock=400,
        ),
        Product(
            id="SKU-014",
            name="Test Laptop Riser",
            category="home_office",
            price=59.0,
            unit_cost=20.0,
            stock=240,
            status="hidden",
            supplier_max_restock=400,
        ),
    ]


@pytest.fixture
def actions():
    """Create valid proposed actions."""

    return [
        PriceAction(
            product_id="SKU-001",
            new_price=99.0,
            reason="Restore previous price.",
        ),
        StatusAction(
            product_id="SKU-014",
            new_status="active",
            reason="Restore product visibility.",
        ),
    ]


@pytest.mark.parametrize(
    "user_input",
    ["yes", "YES", " yes "],
)
def test_explicit_approval(
    monkeypatch,
    products,
    actions,
    user_input,
):

    monkeypatch.setattr(
        "builtins.input",
        lambda _: user_input,
    )

    approved, rejected = request_approval(
        actions,
        products,
    )

    assert len(approved) == 2

    assert len(rejected) == 0

    assert approved == actions


@pytest.mark.parametrize(
    "user_input",
    ["no", "y", "", "invalid"],
)
def test_non_explicit_approval_rejected(
    monkeypatch,
    products,
    actions,
    user_input,
):

    monkeypatch.setattr(
        "builtins.input",
        lambda _: user_input,
    )

    approved, rejected = request_approval(
        actions,
        products,
    )

    assert len(approved) == 0

    assert len(rejected) == 2

    assert rejected == actions


def test_partial_approval(
    monkeypatch,
    products,
    actions,
):

    responses = iter(["yes", "no"])

    monkeypatch.setattr(
        "builtins.input",
        lambda _: next(responses),
    )

    approved, rejected = request_approval(
        actions,
        products,
    )

    assert len(approved) == 1

    assert len(rejected) == 1

    assert approved[0].product_id == "SKU-001"

    assert rejected[0].product_id == "SKU-014"


@pytest.mark.parametrize(
    "exception_type",
    [KeyboardInterrupt, EOFError],
)
def test_interrupted_approval_rejects_all(
    monkeypatch,
    products,
    actions,
    exception_type,
):

    responses = iter(["yes"])

    def interrupted_input(_):

        try:
            return next(responses)

        except StopIteration:
            raise exception_type()

    monkeypatch.setattr(
        "builtins.input",
        interrupted_input,
    )

    approved, rejected = request_approval(
        actions,
        products,
    )

    assert len(approved) == 0

    assert len(rejected) == 2

    assert {
        action.product_id
        for action in rejected
    } == {"SKU-001", "SKU-014"}


def test_unknown_product_rejected(
    monkeypatch,
    products,
):

    action = PriceAction(
        product_id="SKU-UNKNOWN",
        new_price=99.0,
        reason="Unknown product test.",
    )

    monkeypatch.setattr(
        "builtins.input",
        lambda _: "yes",
    )

    approved, rejected = request_approval(
        [action],
        products,
    )

    assert approved == []

    assert rejected == [action]


def test_empty_action_list(products):

    approved, rejected = request_approval(
        [],
        products,
    )

    assert approved == []

    assert rejected == []


def test_no_approved_actions_no_api_calls(
    monkeypatch,
    products,
):

    def unexpected_api_client(*args, **kwargs):

        pytest.fail(
            "API client must not be initialized "
            "when no actions are approved."
        )

    monkeypatch.setattr(
        "agent.execution.StoreAPIClient",
        unexpected_api_client,
    )

    results = execute_approved_actions(
        approved_actions=[],
        approved_products=products,
    )

    assert results == []
