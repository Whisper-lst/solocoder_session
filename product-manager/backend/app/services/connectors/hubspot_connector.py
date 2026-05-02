from datetime import datetime
from typing import Any, Iterable, Optional

import httpx

from app.services.connectors.base import (
    OAuthConnector,
    ConnectorResult,
    SyncProgress,
)


HUBSPOT_SUPPORTED_TABLES = {
    "contacts": {
        "display_name": "Contacts",
        "description": "HubSpot contacts",
        "primary_key": "id",
        "updated_at_field": "updatedAt",
        "created_at_field": "createdAt",
        "endpoint": "/crm/v3/objects/contacts",
        "properties": [
            "email",
            "firstname",
            "lastname",
            "phone",
            "company",
            "website",
            "jobtitle",
            "lifecyclestage",
            "hs_lead_status",
            "hubspot_owner_id",
            "createdate",
            "lastmodifieddate",
        ],
    },
    "companies": {
        "display_name": "Companies",
        "description": "HubSpot companies",
        "primary_key": "id",
        "updated_at_field": "updatedAt",
        "created_at_field": "createdAt",
        "endpoint": "/crm/v3/objects/companies",
        "properties": [
            "name",
            "domain",
            "description",
            "industry",
            "annualrevenue",
            "numberofemployees",
            "city",
            "state",
            "country",
            "hubspot_owner_id",
            "createdate",
            "lastmodifieddate",
        ],
    },
    "deals": {
        "display_name": "Deals",
        "description": "HubSpot deals",
        "primary_key": "id",
        "updated_at_field": "updatedAt",
        "created_at_field": "createdAt",
        "endpoint": "/crm/v3/objects/deals",
        "properties": [
            "dealname",
            "dealstage",
            "pipeline",
            "amount",
            "closedate",
            "dealtype",
            "description",
            "hubspot_owner_id",
            "createdate",
            "lastmodifieddate",
        ],
    },
    "tickets": {
        "display_name": "Tickets",
        "description": "HubSpot service tickets",
        "primary_key": "id",
        "updated_at_field": "updatedAt",
        "created_at_field": "createdAt",
        "endpoint": "/crm/v3/objects/tickets",
        "properties": [
            "subject",
            "content",
            "hs_pipeline",
            "hs_pipeline_stage",
            "hs_ticket_priority",
            "hubspot_owner_id",
            "createdate",
            "lastmodifieddate",
        ],
    },
    "products": {
        "display_name": "Products",
        "description": "HubSpot product library",
        "primary_key": "id",
        "updated_at_field": "updatedAt",
        "created_at_field": "createdAt",
        "endpoint": "/crm/v3/objects/products",
        "properties": [
            "name",
            "description",
            "price",
            "hs_sku",
            "hs_cost_of_goods_sold",
            "hs_recurring_billing_period",
            "createdate",
            "lastmodifieddate",
        ],
    },
    "line_items": {
        "display_name": "Line Items",
        "description": "Deal line items",
        "primary_key": "id",
        "updated_at_field": "updatedAt",
        "created_at_field": "createdAt",
        "endpoint": "/crm/v3/objects/line_items",
        "properties": [
            "name",
            "description",
            "quantity",
            "price",
            "amount",
            "hs_product_id",
            "createdate",
            "lastmodifieddate",
        ],
    },
    "engagements": {
        "display_name": "Engagements",
        "description": "Interactions (calls, emails, meetings, notes)",
        "primary_key": "id",
        "updated_at_field": "updatedAt",
        "created_at_field": "createdAt",
        "endpoint": "/crm/v3/objects/engagements",
        "properties": [
            "hs_engagement_type",
            "hs_body_preview",
            "hs_title",
            "hs_status",
            "hs_timestamp",
            "createdate",
            "lastmodifieddate",
        ],
    },
    "owners": {
        "display_name": "Owners",
        "description": "HubSpot users/owners",
        "primary_key": "id",
        "updated_at_field": "updatedAt",
        "created_at_field": "createdAt",
        "endpoint": "/crm/v3/owners",
        "properties": [],
    },
    "email_events": {
        "display_name": "Email Events",
        "description": "Email engagement events",
        "primary_key": "id",
        "updated_at_field": "created",
        "created_at_field": "created",
        "endpoint": "/email/v1/events",
        "properties": [],
    },
    "campaigns": {
        "display_name": "Campaigns",
        "description": "Marketing campaigns",
        "primary_key": "id",
        "updated_at_field": "updatedAt",
        "created_at_field": "createdAt",
        "endpoint": "/marketing/v3/campaigns",
        "properties": [],
    },
}


class HubSpotConnector(OAuthConnector):
    BASE_URL = "https://api.hubapi.com"

    def __init__(
        self,
        credentials: dict[str, Any],
        config: Optional[dict[str, Any]] = None,
    ):
        super().__init__(credentials, config)
        self._client = None
        self._portal_id = credentials.get("portal_id")

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            headers = {
                "Authorization": f"Bearer {self._access_token}",
                "Content-Type": "application/json",
            }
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

    async def refresh_access_token(self) -> tuple[str, datetime]:
        client_id = self.credentials.get("client_id")
        client_secret = self.credentials.get("client_secret")
        refresh_token = self._refresh_token

        if not all([client_id, client_secret, refresh_token]):
            raise ValueError("Missing required OAuth credentials for refresh")

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                "https://api.hubapi.com/oauth/v1/token",
                data={
                    "grant_type": "refresh_token",
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "refresh_token": refresh_token,
                },
                headers={"Content-Type": "application/x-www-form-urlencoded"},
            )
            response.raise_for_status()
            token_data = response.json()

            new_token = token_data["access_token"]
            expires_in = token_data.get("expires_in", 1800)
            new_expiry = datetime.utcnow().replace(microsecond=0) + datetime.timedelta(
                seconds=expires_in
            )

            return new_token, new_expiry

    async def test_connection(self) -> ConnectorResult:
        try:
            client = self._get_client()
            response = await client.get("/crm/v3/objects/contacts", params={"limit": 1})
            response.raise_for_status()

            return self._format_success(
                data=[],
                metadata={
                    "connected": True,
                    "source_type": "hubspot",
                },
            )
        except httpx.HTTPStatusError as e:
            error_details = {}
            try:
                error_data = e.response.json()
                error_details = error_data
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
            for table_name, table_info in HUBSPOT_SUPPORTED_TABLES.items():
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
                    "source_type": "hubspot",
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
        if table_name not in HUBSPOT_SUPPORTED_TABLES:
            raise ValueError(f"Unsupported table: {table_name}")

        table_info = HUBSPOT_SUPPORTED_TABLES[table_name]
        endpoint = table_info["endpoint"]
        limit = sync_config.get("limit", 100) if sync_config else 100

        progress = SyncProgress(
            table_name=table_name,
            status="running",
        )

        client = self._get_client()
        params: dict[str, Any] = {"limit": limit}

        properties = table_info.get("properties", [])
        if properties:
            params["properties"] = ",".join(properties)

        if last_sync_at:
            updated_at_field = table_info["updated_at_field"]
            params["filterGroups"] = [
                {
                    "filters": [
                        {
                            "propertyName": updated_at_field,
                            "operator": "GTE",
                            "value": last_sync_at.isoformat(),
                        }
                    ]
                }
            ]

        after = None
        has_more = True
        total_processed = 0

        while has_more:
            if after:
                params["after"] = after

            try:
                response = await client.get(endpoint, params=params)
                response.raise_for_status()
                data = response.json()

                items = data.get("results", [])
                paging = data.get("paging", {})
                has_more = paging and "next" in paging
                if has_more:
                    after = paging["next"].get("after")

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

    def _process_item(self, item: dict[str, Any], table_name: str) -> dict[str, Any]:
        processed = item.copy()

        properties = processed.pop("properties", {})
        if properties:
            for key, value in properties.items():
                if key not in processed:
                    processed[key] = value

        associations = processed.pop("associations", {})
        if associations:
            for assoc_name, assoc_data in associations.items():
                results = assoc_data.get("results", [])
                if results:
                    processed[f"{assoc_name}_ids"] = [r.get("id") for r in results]

        return processed

    def get_supported_tables(self) -> list[str]:
        return list(HUBSPOT_SUPPORTED_TABLES.keys())

    def get_table_schema(self, table_name: str) -> dict[str, Any]:
        if table_name not in HUBSPOT_SUPPORTED_TABLES:
            raise ValueError(f"Unsupported table: {table_name}")
        return HUBSPOT_SUPPORTED_TABLES[table_name]
