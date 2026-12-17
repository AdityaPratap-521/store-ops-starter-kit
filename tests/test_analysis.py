
import pytest

from agent.api_client import StoreAPIClient
from agent.tools import StoreTools

from agent.analysis import (
    percentage_change,
    conversion_rate,
    analyze_store_performance,
    analyze_product_performance,
    analyze_inventory_risks,
    analyze_change_events,
)


DEFAULT_FAULTS = {
    "rate_limit_every": 7,
    "silent_price_fail_mode": "first_write",
    "status_lag_seconds": 2.0,
}


@pytest.fixture(scope="module")
def store_data():
    """Load the original deterministic store dataset."""

    with StoreAPIClient() as client:

        client.post("/admin/reset")

        try:

            client.post(
                "/admin/faults",
                DEFAULT_FAULTS,
            )

            tools = StoreTools(client)

            yield {
                "products": tools.get_products(),
                "metrics": tools.get_metrics(),
                "change_history": tools.get_change_history(),
                "restock_orders": tools.get_restock_orders(),
            }

        finally:

            client.post("/admin/reset")

            client.post(
                "/admin/faults",
                DEFAULT_FAULTS,
            )


def test_seed_dataset_loaded(store_data):
    """Verify the expected seed dataset."""

    assert len(store_data["products"]) == 20

    assert len(store_data["metrics"]) == 600

    assert len(store_data["change_history"]) == 4

    assert len(store_data["restock_orders"]) == 2


def test_percentage_change():

    assert percentage_change(100, 80) == -20.0

    assert percentage_change(100, 120) == 20.0

    assert percentage_change(100, 100) == 0.0

    assert percentage_change(0, 100) is None


def test_conversion_rate():

    assert conversion_rate(10, 100) == 10.0

    assert conversion_rate(0, 100) == 0.0

    assert conversion_rate(0, 0) == 0.0


def test_store_revenue_decline(store_data):
    """Verify the planted revenue decline."""

    result = analyze_store_performance(
        store_data["metrics"]
    )

    changes = result["changes"]

    assert result["baseline"]["days"] == 19

    assert result["recent"]["days"] == 10

    assert result["baseline"]["daily_revenue"] == (
        pytest.approx(16225.37, abs=0.01)
    )

    assert result["recent"]["daily_revenue"] == (
        pytest.approx(13173.40, abs=0.01)
    )

    assert changes["daily_revenue_change_pct"] == (
        pytest.approx(-18.81, abs=0.01)
    )


def test_traffic_remains_relatively_stable(store_data):
    """Revenue declined despite relatively stable traffic."""

    result = analyze_store_performance(
        store_data["metrics"]
    )

    changes = result["changes"]

    assert changes["daily_page_views_change_pct"] == (
        pytest.approx(-1.52, abs=0.01)
    )

    assert changes["daily_orders_change_pct"] == (
        pytest.approx(-18.50, abs=0.01)
    )

    assert changes["conversion_rate_change_pct"] == (
        pytest.approx(-17.24, abs=0.01)
    )


def test_product_performance_analysis(store_data):
    """Verify product-level revenue loss calculations."""

    results = analyze_product_performance(
        store_data["metrics"]
    )

    assert len(results) == 20

    product_ids = {
        item["product_id"]
        for item in results
    }

    assert "SKU-001" in product_ids

    assert "SKU-014" in product_ids

    losses = [
        item["daily_revenue_loss"]
        for item in results
    ]

    assert losses == sorted(
        losses,
        reverse=True,
    )

    top_two_products = {
        item["product_id"]
        for item in results[:2]
    }

    assert top_two_products == {
        "SKU-001",
        "SKU-014",
    }


def test_excessive_price_increase_detected(store_data):
    """Identify SKU-001 as a likely root cause."""

    results = analyze_change_events(
        store_data["products"],
        store_data["metrics"],
        store_data["change_history"],
    )

    finding = next(
        item for item in results
        if item["product_id"] == "SKU-001"
    )

    assert finding["root_cause"] == (
        "excessive_price_increase"
    )

    assert finding["previous_price"] == 99.0

    assert finding["current_price"] == 139.0

    assert finding["price_change_pct"] == (
        pytest.approx(40.40, abs=0.01)
    )

    assert finding["orders_change_pct"] == (
        pytest.approx(-78.16, abs=0.01)
    )

    assert finding["daily_revenue_loss"] == (
        pytest.approx(2200.21, abs=0.01)
    )


def test_hidden_product_detected(store_data):
    """Identify SKU-014 as a likely root cause."""

    results = analyze_change_events(
        store_data["products"],
        store_data["metrics"],
        store_data["change_history"],
    )

    finding = next(
        item for item in results
        if item["product_id"] == "SKU-014"
    )

    assert finding["root_cause"] == "product_hidden"

    assert finding["current_status"] == "hidden"

    assert finding["current_stock"] == 240

    assert finding["after_daily_orders"] == 0

    assert finding["orders_change_pct"] == -100.0

    assert finding["daily_revenue_loss"] == (
        pytest.approx(1742.76, abs=0.01)
    )


def test_correct_root_causes_identified(store_data):
    """Identify the planted issues without false positives."""

    results = analyze_change_events(
        store_data["products"],
        store_data["metrics"],
        store_data["change_history"],
    )

    actual_root_causes = {
        (
            item["product_id"],
            item["root_cause"],
        )
        for item in results
    }

    expected_root_causes = {
        (
            "SKU-001",
            "excessive_price_increase",
        ),
        (
            "SKU-014",
            "product_hidden",
        ),
    }

    assert actual_root_causes == expected_root_causes


def test_urgent_inventory_risk_detected(store_data):
    """Identify the urgent shortage of SKU-008."""

    results = analyze_inventory_risks(
        store_data["products"],
        store_data["metrics"],
        store_data["restock_orders"],
    )

    finding = next(
        item for item in results
        if item["product_id"] == "SKU-008"
    )

    assert finding["current_stock"] == 105

    assert finding["avg_daily_orders"] == (
        pytest.approx(34.67, abs=0.01)
    )

    assert finding["days_remaining"] == (
        pytest.approx(3.03, abs=0.01)
    )

    assert finding["risk_level"] == "high"

    assert finding["requires_restock"] is True

    assert finding["open_restock_orders"] == 0

    assert finding["recommended_restock_quantity"] == 381

    assert finding["estimated_restock_cost"] == 10668.0

    assert (
        finding["recommended_restock_quantity"]
        <= finding["supplier_max_restock"]
    )


def test_duplicate_restock_not_recommended(store_data):
    """SKU-019 is out of stock but already has an order."""

    results = analyze_inventory_risks(
        store_data["products"],
        store_data["metrics"],
        store_data["restock_orders"],
    )

    finding = next(
        item for item in results
        if item["product_id"] == "SKU-019"
    )

    assert finding["current_stock"] == 0

    assert finding["risk_level"] == "out_of_stock"

    assert finding["open_restock_orders"] == 1

    assert finding["incoming_stock"] == 300

    assert finding["requires_restock"] is False

    assert finding["recommended_restock_quantity"] == 0


def test_only_required_restock_recommended(store_data):
    """Only SKU-008 should require a new restock order."""

    results = analyze_inventory_risks(
        store_data["products"],
        store_data["metrics"],
        store_data["restock_orders"],
    )

    required_restock_products = {
        item["product_id"]
        for item in results
        if item["requires_restock"]
    }

    assert required_restock_products == {
        "SKU-008"
    }
