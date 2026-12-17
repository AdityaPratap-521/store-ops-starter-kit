
import time

from typing import Any

import httpx

from agent.config import (
    STORE_API_URL,
    REQUEST_TIMEOUT,
    MAX_RETRIES,
    RETRY_DELAY,
)

from agent.tracing import trace_event


class StoreAPIError(Exception):
    """Custom exception for Store API errors."""

    pass


class StoreAPIClient:
    """HTTP client for the Store Operations API."""

    def __init__(
        self,
        base_url: str = STORE_API_URL,
    ):

        self.client = httpx.Client(
            base_url=base_url,
            timeout=REQUEST_TIMEOUT,
        )

    def request(
        self,
        method: str,
        endpoint: str,
        **kwargs: Any,
    ) -> Any:
        """Execute an API request with retry and tracing."""

        method = method.upper()

        for attempt in range(MAX_RETRIES + 1):

            trace_event(
                "api_request",
                method=method,
                endpoint=endpoint,
                attempt=attempt + 1,
                inputs={
                    "params": kwargs.get("params"),
                    "json": kwargs.get("json"),
                },
            )

            start_time = time.perf_counter()

            try:

                response = self.client.request(
                    method,
                    endpoint,
                    **kwargs,
                )

            except httpx.RequestError as error:

                latency = round(
                    time.perf_counter() - start_time,
                    3,
                )

                trace_event(
                    "api_error",
                    method=method,
                    endpoint=endpoint,
                    attempt=attempt + 1,
                    latency_seconds=latency,
                    error_type=type(error).__name__,
                    error=str(error),
                )

                raise StoreAPIError(
                    f"API connection failed: {error}"
                ) from error

            latency = round(
                time.perf_counter() - start_time,
                3,
            )

            try:

                response_data = response.json()

                valid_json = True

            except ValueError:

                response_data = response.text

                valid_json = False

            trace_event(
                "api_response",
                method=method,
                endpoint=endpoint,
                attempt=attempt + 1,
                status_code=response.status_code,
                latency_seconds=latency,
                output=response_data,
            )

            # Handle rate limiting.
            if response.status_code == 429:

                if attempt >= MAX_RETRIES:

                    trace_event(
                        "api_retry_exhausted",
                        method=method,
                        endpoint=endpoint,
                        attempts=attempt + 1,
                        status_code=429,
                    )

                    raise StoreAPIError(
                        "Rate limit exceeded after "
                        "maximum retry attempts."
                    )

                retry_after = response.headers.get(
                    "Retry-After",
                    "0",
                )

                try:

                    retry_after_seconds = float(
                        retry_after
                    )

                except ValueError:

                    retry_after_seconds = 0.0

                delay = max(
                    RETRY_DELAY * (2 ** attempt),
                    retry_after_seconds,
                )

                trace_event(
                    "api_retry",
                    method=method,
                    endpoint=endpoint,
                    attempt=attempt + 1,
                    next_attempt=attempt + 2,
                    reason="HTTP 429 rate limit",
                    delay_seconds=delay,
                )

                print(
                    f"[Rate Limit] Retrying in "
                    f"{delay:.1f} seconds..."
                )

                time.sleep(delay)

                continue

            # Handle other HTTP errors.
            try:

                response.raise_for_status()

            except httpx.HTTPStatusError as error:

                trace_event(
                    "api_error",
                    method=method,
                    endpoint=endpoint,
                    attempt=attempt + 1,
                    status_code=response.status_code,
                    error_type=type(error).__name__,
                    error=str(error),
                )

                raise StoreAPIError(
                    f"API request failed: "
                    f"{response.status_code} - "
                    f"{response.text}"
                ) from error

            # Validate the response format.
            if not valid_json:

                trace_event(
                    "api_error",
                    method=method,
                    endpoint=endpoint,
                    error_type="InvalidJSON",
                    error="API returned invalid JSON.",
                )

                raise StoreAPIError(
                    "API returned an invalid JSON response."
                )

            return response_data

        raise StoreAPIError(
            "API request failed after retry attempts."
        )

    def get(
        self,
        endpoint: str,
        params: dict | None = None,
    ) -> Any:
        """Execute a GET request."""

        return self.request(
            "GET",
            endpoint,
            params=params,
        )

    def post(
        self,
        endpoint: str,
        data: dict | None = None,
    ) -> Any:
        """Execute a POST request."""

        return self.request(
            "POST",
            endpoint,
            json=data,
        )

    def patch(
        self,
        endpoint: str,
        data: dict,
    ) -> Any:
        """Execute a PATCH request."""

        return self.request(
            "PATCH",
            endpoint,
            json=data,
        )

    def close(self) -> None:
        """Close the HTTP client."""

        self.client.close()

    def __enter__(self):
        """Enter the context manager."""

        return self

    def __exit__(
        self,
        exc_type,
        exc_value,
        traceback,
    ):
        """Close the client when leaving the context."""

        self.close()
