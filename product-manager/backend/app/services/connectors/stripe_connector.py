from datetime import datetime
from typing import Any, Iterable, Optional

import httpx

from app.services.connectors.base import (
    BaseConnector,
    ConnectorResult,
    SyncProgress,
)


STRIPE_SUPPORTED_TABLES = {
    "customers": {
        "display_name": "Customers",
        "description": "Stripe customers",
        "primary_key": "id",
        "updated_at_field": "updated",
        "created_at_field": "created",
        "endpoint": "/v1/customers",
        "expand_fields": ["invoice_settings", "subscriptions"],
    },
    "subscriptions": {
        "display_name": "Subscriptions",
        "description": "Active and past subscriptions",
        "primary_key": "id",
        "updated_at_field": "updated",
        "created_at_field": "created",
        "endpoint": "/v1/subscriptions",
        "expand_fields": ["customer", "latest_invoice", "plan"],
    },
    "invoices": {
        "display_name": "Invoices",
        "description": "Invoice records",
        "primary_key": "id",
        "updated_at_field": "updated",
        "created_at_field": "created",
        "endpoint": "/v1/invoices",
        "expand_fields": ["customer", "subscription", "charge"],
    },
    "charges": {
        "display_name": "Charges",
        "description": "Payment charges",
        "primary_key": "id",
        "updated_at_field": "updated",
        "created_at_field": "created",
        "endpoint": "/v1/charges",
        "expand_fields": ["customer", "invoice"],
    },
    "products": {
        "display_name": "Products",
        "description": "Product catalog",
        "primary_key": "id",
        "updated_at_field": "updated",
        "created_at_field": "created",
        "endpoint": "/v1/products",
        "expand_fields": ["default_price"],
    },
    "plans": {
        "display_name": "Plans",
        "description": "Pricing plans",
        "primary_key": "id",
        "updated_at_field": "updated",
        "created_at_field": "created",
        "endpoint": "/v1/plans",
        "expand_fields": ["product"],
    },
    "events": {
        "display_name": "Events",
        "description": "Stripe webhook events",
        "primary_key": "id",
        "updated_at_field": "created",
        "created_at_field": "created",
        "endpoint": "/v1/events",
        "expand_fields": ["data.object"],
    },
    "balance_transactions": {
        "display_name": "Balance Transactions",
        "description": "Balance movements",
        "primary_key": "id",
        "updated_at_field": "created",
        "created_at_field": "created",
        "endpoint": "/v1/balance_transactions",
        "expand_fields": [],
    },
    "payouts": {
        "display_name": "Payouts",
        "description": "Bank account payouts",
        "primary_key": "id",
        "updated_at_field": "updated",
        "created_at_field": "created",
        "endpoint": "/v1/payouts",
        "expand_fields": [],
    },
    "coupons": {
        "display_name": "Coupons",
        "description": "Discount coupons",
        "primary_key": "id",
        "updated_at_field": "updated",
        "created_at_field": "created",
        "endpoint": "/v1/coupons",
        "expand_fields": [],
    },
    "discounts": {
        "display_name": "Discounts",
        "description": "Applied discounts",
        "primary_key": "id",
        "updated_at_field": "created",
        "created_at_field": "created",
        "endpoint": "/v1/discounts",
        "expand_fields": ["customer", "subscription"],
    },
}


class StripeConnector(BaseConnector):
    BASE_URL = "https://api.stripe.com"
    API_VERSION = "2023-10-16"

    def __init__(
        self,
        credentials: dict[str, Any],
        config: Optional[dict[str, Any]] = None,
    ):
        super().__init__(credentials, config)
        self._api_key = credentials.get("api_key")
        self._account_id = credentials.get("account_id")
        self._client = None

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = {
                "Authorization": f"Bearer {self._api_key}",
                "Stripe-Version": self.API_VERSION,
            }
            if self._account_id:
                headers["Stripe-Account"] = self._account_id
            self._client = httpx.AsyncClient(
                base_url=self.BASE_URL,
                headers=headers,
                timeout=60.0,
            )
        return self._client

    async def close(self):
        if self._client:
            await self._client.aclose()
            self._client = None

    async def test_connection(self) -> ConnectorResult:
        try:
            client = self._get_client()
            response = await client.get("/v1/account")
            response.raise_for_status()
            account_data = response.json()

            return self._format_success(
                data=[],
                metadata={
                    "account_id": account_data.get("id"),
                    "business_name": account_data.get("business_profile", {}).get("name"),
                    "email": account_data.get("email"),
                    "country": account_data.get("country"),
                },
            )
        except httpx.HTTPStatusError as e:
            error_details = {}
            try:
                error_data = e.response.json()
                error_details = error_data.get("error", {})
            except Exception:
                pass

            return self._format_error(
                message=f"Connection failed: {e.response.status_code}",
                details={
                    "status_code": e.response.status_code,
                    "error": error_details,
                },
            )
        except Exception as e:
            return self._format_error(
                message=f"Connection error: {str(e)}",
                details={"error_type": type(e).__name__},
            )

    async def discover(self) -> ConnectorResult:
        try:
            tables = []
            for table_name, table_info in STRIPE_SUPPORTED_TABLES.items():
                tables.append({
                    "name": table_name,
                    "display_name": table_info["display_name"],
                    "description": table_info["description"],
                    "primary_key": table_info["primary_key"],
                })

            return self._format_success(
                data=tables,
                metadata={
                    "total_tables": len(tables),
                    "source_type": "stripe",
                },
            )
        except Exception as e:
            return self._format_error(
                message=f"Discovery failed: {str(e)}",
            )

    async def sync(
        self,
        table_name: str,
        last_sync_at: Optional[datetime] = None,
        sync_config: Optional[dict[str, Any]] = None,
    ) -> Iterable[dict[str, Any]]:
        if table_name not in STRIPE_SUPPORTED_TABLES:
            raise ValueError(f"Unsupported table: {table_name}")

        table_info = STRIPE_SUPPORTED_TABLES[table_name]
        endpoint = table_info["endpoint"]
        limit = sync_config.get("limit", 100) if sync_config else 100

        progress = SyncProgress(
            table_name=table_name,
            status="running",
        )

        client = self._get_client()
        params: dict[str, Any] = {"limit": limit}

        if last_sync_at:
            updated_at_field = table_info["updated_at_field"]
            params[updated_at_field] = {
                "gte": int(last_sync_at.timestamp()),
            }

        starting_after = None
        has_more = True
        total_processed = 0

        while has_more:
            if starting_after:
                params["starting_after"] = starting_after

            try:
                response = await client.get(endpoint, params=params)
                response.raise_for_status()
                data = response.json()

                items = data.get("data", [])
                has_more = data.get("has_more", False)

                for item in items:
                    processed_item = self._process_item(item, table_name)
                    yield processed_item
                    total_processed += 1

                    progress.records_processed = total_processed
                    progress.records_succeeded = total_processed
                    self._report_progress(progress)

                if items:
                    starting_after = items[-1]["id"]
                else:
                    has_more = False

            except httpx.HTTPStatusError as e:
                progress.status = "failed"
                progress.records_failed += 1
                self._report_progress(progress)
                raise e

        progress.status = "success"
        self._report_progress(progress)

    def _process_item(self, item: dict[str, Any], table_name: str) -> dict[str, Any]:
        processed = item.copy()

        for key, value in processed.items():
            if isinstance(value, dict) and "object" in value:
                processed[f"{key}_object"] = value.get("object")

        if "created" in processed:
            created_ts = processed["created"]
            if isinstance(created_ts, (int, float)):
                processed["created_dt"] = datetime.fromtimestamp(created_ts).isoformat()

        if "updated" in processed:
            updated_ts = processed["updated"]
            if isinstance(updated_ts, (int, float)):
                processed["updated_dt"] = datetime.fromtimestamp(updated_ts).isoformat()

        if "period" in processed and isinstance(processed["period"], dict):
            period = processed["period"]
            for key in ["start", "end"]:
                if key in period and isinstance(period[key], (int, float)):
                    processed[f"period_{key}_dt"] = datetime.fromtimestamp(period[key]).isoformat()

        return processed

    def get_supported_tables(self) -> list[str]:
        return list(STRIPE_SUPPORTED_TABLES.keys())

    def get_table_schema(self, table_name: str) -> dict[str, Any]:
        if table_name not in STRIPE_SUPPORTED_TABLES:
            raise ValueError(f"Unsupported table: {table_name}")
        return STRIPE_SUPPORTED_TABLES[table_name]
