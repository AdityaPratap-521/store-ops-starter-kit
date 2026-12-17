
from typing import Literal

from agent.api_client import StoreAPIClient
from agent.schemas import (
    Product,
    DailyMetric,
    ChangeEvent,
    RestockOrder,
    PriceUpdateRequest,
    PriceUpdateResponse,
    StatusUpdateRequest,
    StatusUpdateResponse,
    CreateRestockRequest,
)


class StoreTools:
    """Typed tools for interacting with the Mock Store API."""

    def __init__(self, client: StoreAPIClient):
        self.client = client

    @staticmethod
    def _clean_params(**kwargs) -> dict:
        """Remove optional parameters that are None."""
        return {
            key: value
            for key, value in kwargs.items()
            if value is not None
        }

    # ==========================================
    # READ TOOLS
    # ==========================================

    def get_products(
        self,
        category: str | None = None,
        status: Literal["active", "hidden"] | None = None,
    ) -> list[Product]:
        """Retrieve products with optional filters."""

        params = self._clean_params(
            category=category,
            status=status,
        )

        data = self.client.get("/products", params=params)

        return [Product.model_validate(item) for item in data]

    def get_product(self, product_id: str) -> Product:
        """Retrieve a single product by its ID."""

        data = self.client.get(f"/products/{product_id}")

        return Product.model_validate(data)

    def get_metrics(
        self,
        product_id: str | None = None,
        category: str | None = None,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> list[DailyMetric]:
        """Retrieve daily sales and traffic metrics."""

        params = self._clean_params(
            product_id=product_id,
            category=category,
            start_date=start_date,
            end_date=end_date,
        )

        data = self.client.get("/metrics", params=params)

        return [
            DailyMetric.model_validate(item)
            for item in data
        ]

    def get_change_history(
        self,
        product_id: str | None = None,
        since: str | None = None,
    ) -> list[ChangeEvent]:
        """Retrieve historical price and status changes."""

        params = self._clean_params(
            product_id=product_id,
            since=since,
        )

        data = self.client.get(
            "/change-history",
            params=params,
        )

        return [
            ChangeEvent.model_validate(item)
            for item in data
        ]

    def get_restock_orders(
        self,
        product_id: str | None = None,
        status: Literal[
            "open", "received", "cancelled"
        ] | None = None,
    ) -> list[RestockOrder]:
        """Retrieve inventory restock orders."""

        params = self._clean_params(
            product_id=product_id,
            status=status,
        )

        data = self.client.get(
            "/restock-orders",
            params=params,
        )

        return [
            RestockOrder.model_validate(item)
            for item in data
        ]

    # ==========================================
    # INTERNAL WRITE OPERATIONS
    # Only invoke through the approved workflow.
    # ==========================================

    def _update_price(
        self,
        product_id: str,
        price: float,
        reason: str,
    ) -> PriceUpdateResponse:
        """Submit a product price update."""

        payload = PriceUpdateRequest(
            price=price,
            reason=reason,
        )

        data = self.client.patch(
            f"/products/{product_id}/price",
            data=payload.model_dump(),
        )

        return PriceUpdateResponse.model_validate(data)

    def _update_status(
        self,
        product_id: str,
        status: Literal["active", "hidden"],
        reason: str,
    ) -> StatusUpdateResponse:
        """Submit a product visibility update."""

        payload = StatusUpdateRequest(
            status=status,
            reason=reason,
        )

        data = self.client.patch(
            f"/products/{product_id}/status",
            data=payload.model_dump(),
        )

        return StatusUpdateResponse.model_validate(data)

    def _create_restock_order(
        self,
        product_id: str,
        quantity: int,
        reason: str,
    ) -> RestockOrder:
        """Submit a new inventory restock order."""

        payload = CreateRestockRequest(
            product_id=product_id,
            quantity=quantity,
            reason=reason,
        )

        data = self.client.post(
            "/restock-orders",
            data=payload.model_dump(),
        )

        return RestockOrder.model_validate(data)
