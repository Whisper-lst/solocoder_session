from datetime import datetime
from typing import Any, Iterable, Optional
import base64

import httpx

from app.services.connectors.base import (
    BaseConnector,
    ConnectorResult,
    SyncProgress,
)


ZENDESK_SUPPORTED_TABLES = {
    "tickets": {
        "display_name": "Tickets",
        "description": "Zendesk support tickets",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/tickets",
        "list_endpoint": "/api/v2/incremental/tickets",
    },
    "users": {
        "display_name": "Users",
        "description": "Zendesk users (agents, end-users)",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/users",
        "list_endpoint": "/api/v2/incremental/users",
    },
    "organizations": {
        "display_name": "Organizations",
        "description": "Zendesk organizations",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/organizations",
        "list_endpoint": "/api/v2/incremental/organizations",
    },
    "ticket_metrics": {
        "display_name": "Ticket Metrics",
        "description": "Ticket performance metrics",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/ticket_metrics",
        "list_endpoint": "/api/v2/ticket_metrics",
    },
    "satisfaction_ratings": {
        "display_name": "Satisfaction Ratings",
        "description": "Customer satisfaction ratings",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/satisfaction_ratings",
        "list_endpoint": "/api/v2/satisfaction_ratings",
    },
    "groups": {
        "display_name": "Groups",
        "description": "Agent groups",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/groups",
        "list_endpoint": "/api/v2/groups",
    },
    "brands": {
        "display_name": "Brands",
        "description": "Help center brands",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/brands",
        "list_endpoint": "/api/v2/brands",
    },
    "ticket_forms": {
        "display_name": "Ticket Forms",
        "description": "Ticket form definitions",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/ticket_forms",
        "list_endpoint": "/api/v2/ticket_forms",
    },
    "ticket_fields": {
        "display_name": "Ticket Fields",
        "description": "Custom ticket fields",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/ticket_fields",
        "list_endpoint": "/api/v2/ticket_fields",
    },
    "user_fields": {
        "display_name": "User Fields",
        "description": "Custom user fields",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/user_fields",
        "list_endpoint": "/api/v2/user_fields",
    },
    "organization_fields": {
        "display_name": "Organization Fields",
        "description": "Custom organization fields",
        "primary_key": "id",
        "updated_at_field": "updated_at",
        "created_at_field": "created_at",
        "endpoint": "/api/v2/organization_fields",
        "list_endpoint": "/api/v2/organization_fields",
    },
}


class ZendeskConnector(BaseConnector):
    def __init__(
        self,
        credentials: dict[str, Any],
        config: Optional[dict[str, Any]] = None,
    ):
        super().__init__(credentials, config)
        self._subdomain = credentials.get("subdomain")
        self._email = credentials.get("email")
        self._api_token = credentials.get("api_token")
        self._client = None

    @property
    def base_url(self) -> str:
        return f"https://{self._subdomain}.zendesk.com"

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            auth_string = f"{self._email}/token:{self._api_token}"
            encoded_auth = base64.b64encode(auth_string.encode()).decode()

            headers = {
                "Authorization": f"Basic {encoded_auth}",
                "Content-Type": "application/json",
            }
            self._client = httpx.AsyncClient(
                base_url=self.base_url,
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
            response = await client.get("/api/v2/users/me")
            response.raise_for_status()
            user_data = response.json().get("user", {})

            return self._format_success(
                data=[],
                metadata={
                    "user_id": user_data.get("id"),
                    "name": user_data.get("name"),
                    "email": user_data.get("email"),
                    "role": user_data.get("role"),
                },
            )
        except httpx.HTTPStatusError as e:
            error_details = {}
            try:
                error_data = e.response.json()
                error_details = error_data.get("error", error_data)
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
            for table_name, table_info in ZENDESK_SUPPORTED_TABLES.items():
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
                    "source_type": "zendesk",
                    "subdomain": self._subdomain,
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
        if table_name not in ZENDESK_SUPPORTED_TABLES:
            raise ValueError(f"Unsupported table: {table_name}")

        table_info = ZENDESK_SUPPORTED_TABLES[table_name]

        if last_sync_at and "list_endpoint" in table_info:
            async for record in self._sync_incremental(
                table_name,
                table_info,
                last_sync_at,
                sync_config,
            ):
                yield record
        else:
            async for record in self._sync_full(
                table_name,
                table_info,
                sync_config,
            ):
                yield record

    async def _sync_incremental(
        self,
        table_name: str,
        table_info: dict[str, Any],
        last_sync_at: datetime,
        sync_config: Optional[dict[str, Any]] = None,
    ) -> Iterable[dict[str, Any]]:
        endpoint = table_info["list_endpoint"]
        limit = sync_config.get("limit", 1000) if sync_config else 1000

        progress = SyncProgress(
            table_name=table_name,
            status="running",
        )

        client = self._get_client()
        start_time = int(last_sync_at.timestamp())

        params: dict[str, Any] = {
            "start_time": start_time,
            "per_page": limit,
        }

        has_more = True
        cursor = None
        total_processed = 0

        while has_more:
            if cursor:
                params = {"cursor": cursor}

            try:
                response = await client.get(endpoint, params=params)
                response.raise_for_status()
                data = response.json()

                root_key = table_name if table_name in data else table_name.rstrip("s")
                items = data.get(root_key, data.get("results", []))

                after_cursor = data.get("after_cursor", data.get("next_page"))
                has_more = bool(after_cursor) and bool(items)
                if has_more and isinstance(after_cursor, str):
                    cursor = after_cursor

                for item in items:
                    processed_item = self._process_item(item, table_name)
                    yield processed_item
                    total_processed += 1

                    progress.records_processed = total_processed
                    progress.records_succeeded = total_processed
                    self._report_progress(progress)

                if not items:
                    has_more = False

            except httpx.HTTPStatusError as e:
                progress.status = "failed"
                progress.records_failed += 1
                self._report_progress(progress)
                raise e

        progress.status = "success"
        self._report_progress(progress)

    async def _sync_full(
        self,
        table_name: str,
        table_info: dict[str, Any],
        sync_config: Optional[dict[str, Any]] = None,
    ) -> Iterable[dict[str, Any]]:
        endpoint = table_info["endpoint"]
        limit = sync_config.get("limit", 100) if sync_config else 100

        progress = SyncProgress(
            table_name=table_name,
            status="running",
        )

        client = self._get_client()
        params: dict[str, Any] = {"per_page": limit, "page": 1}

        has_more = True
        page = 1
        total_processed = 0

        while has_more:
            try:
                response = await client.get(endpoint, params=params)
                response.raise_for_status()
                data = response.json()

                root_key = table_name if table_name in data else table_name.rstrip("s")
                items = data.get(root_key, data.get("results", []))

                for item in items:
                    processed_item = self._process_item(item, table_name)
                    yield processed_item
                    total_processed += 1

                    progress.records_processed = total_processed
                    progress.records_succeeded = total_processed
                    self._report_progress(progress)

                page += 1
                params["page"] = page

                if not items or len(items) < limit:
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

        for key in ["via", "custom_fields"]:
            if key in processed and isinstance(processed[key], (dict, list)):
                import json

                processed[f"{key}_json"] = json.dumps(processed[key])

        if "created_at" in processed:
            processed["created_at_dt"] = processed["created_at"]

        if "updated_at" in processed:
            processed["updated_at_dt"] = processed["updated_at"]

        return processed

    def get_supported_tables(self) -> list[str]:
        return list(ZENDESK_SUPPORTED_TABLES.keys())

    def get_table_schema(self, table_name: str) -> dict[str, Any]:
        if table_name not in ZENDESK_SUPPORTED_TABLES:
            raise ValueError(f"Unsupported table: {table_name}")
        return ZENDESK_SUPPORTED_TABLES[table_name]
