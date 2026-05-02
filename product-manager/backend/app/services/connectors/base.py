from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Iterable, Optional

from pydantic import BaseModel


class SyncProgress(BaseModel):
    table_name: str
    records_processed: int = 0
    records_succeeded: int = 0
    records_failed: int = 0
    total_records: Optional[int] = None
    status: str = "running"


class ConnectorResult(BaseModel):
    success: bool
    records_processed: int = 0
    records_succeeded: int = 0
    records_failed: int = 0
    data: list[dict[str, Any]] = []
    error_message: Optional[str] = None
    error_details: Optional[dict[str, Any]] = None
    metadata: dict[str, Any] = {}


class BaseConnector(ABC):
    def __init__(
        self,
        credentials: dict[str, Any],
        config: Optional[dict[str, Any]] = None,
    ):
        self.credentials = credentials
        self.config = config or {}
        self._progress_callbacks: list = []

    def add_progress_callback(self, callback):
        self._progress_callbacks.append(callback)

    def _report_progress(self, progress: SyncProgress):
        for callback in self._progress_callbacks:
            try:
                callback(progress)
            except Exception:
                pass

    @abstractmethod
    async def test_connection(self) -> ConnectorResult:
        """测试与数据源的连接"""
        pass

    @abstractmethod
    async def discover(self) -> ConnectorResult:
        """发现数据源中可用的表/对象"""
        pass

    @abstractmethod
    async def sync(
        self,
        table_name: str,
        last_sync_at: Optional[datetime] = None,
        sync_config: Optional[dict[str, Any]] = None,
    ) -> Iterable[dict[str, Any]]:
        """同步指定表的数据"""
        pass

    @abstractmethod
    def get_supported_tables(self) -> list[str]:
        """获取支持的表列表"""
        pass

    @abstractmethod
    def get_table_schema(self, table_name: str) -> dict[str, Any]:
        """获取指定表的schema"""
        pass

    def get_primary_key(self, table_name: str) -> Optional[str]:
        """获取主键字段名"""
        schema = self.get_table_schema(table_name)
        return schema.get("primary_key")

    def get_updated_at_field(self, table_name: str) -> Optional[str]:
        """获取增量同步字段"""
        schema = self.get_table_schema(table_name)
        return schema.get("updated_at_field", "updated_at")

    def get_created_at_field(self, table_name: str) -> Optional[str]:
        """获取创建时间字段"""
        schema = self.get_table_schema(table_name)
        return schema.get("created_at_field", "created_at")

    async def sync_incremental(
        self,
        table_name: str,
        last_sync_at: Optional[datetime] = None,
        sync_config: Optional[dict[str, Any]] = None,
    ) -> Iterable[dict[str, Any]]:
        """增量同步"""
        async for record in self.sync(table_name, last_sync_at, sync_config):
            yield record

    async def sync_full(
        self,
        table_name: str,
        sync_config: Optional[dict[str, Any]] = None,
    ) -> Iterable[dict[str, Any]]:
        """全量同步"""
        async for record in self.sync(table_name, None, sync_config):
            yield record

    def _validate_required_credentials(self, required_fields: list[str]) -> tuple[bool, list[str]]:
        """验证必需的凭证字段"""
        missing_fields = []
        for field in required_fields:
            if field not in self.credentials or not self.credentials[field]:
                missing_fields.append(field)
        return len(missing_fields) == 0, missing_fields

    def _format_error(self, message: str, details: Optional[dict] = None) -> ConnectorResult:
        """格式化错误结果"""
        return ConnectorResult(
            success=False,
            error_message=message,
            error_details=details or {},
        )

    def _format_success(
        self,
        data: list[dict],
        metadata: Optional[dict] = None,
    ) -> ConnectorResult:
        """格式化成功结果"""
        return ConnectorResult(
            success=True,
            records_processed=len(data),
            records_succeeded=len(data),
            data=data,
            metadata=metadata or {},
        )


class OAuthConnector(BaseConnector):
    """OAuth认证的连接器基类"""

    def __init__(
        self,
        credentials: dict[str, Any],
        config: Optional[dict[str, Any]] = None,
    ):
        super().__init__(credentials, config)
        self._access_token = credentials.get("access_token")
        self._refresh_token = credentials.get("refresh_token")
        self._expires_at = credentials.get("expires_at")

    @abstractmethod
    async def refresh_access_token(self) -> tuple[str, datetime]:
        """刷新访问令牌"""
        pass

    def _is_token_expired(self) -> bool:
        """检查令牌是否过期"""
        if not self._expires_at:
            return False
        return datetime.utcnow() >= self._expires_at

    async def _ensure_valid_token(self):
        """确保使用有效的令牌"""
        if self._is_token_expired() and self._refresh_token:
            new_token, new_expiry = await self.refresh_access_token()
            self._access_token = new_token
            self.credentials["access_token"] = new_token
            self.credentials["expires_at"] = new_expiry

    async def make_authenticated_request(
        self,
        method: str,
        url: str,
        **kwargs,
    ) -> Any:
        """发送带认证的请求"""
        await self._ensure_valid_token()

        import httpx

        headers = kwargs.pop("headers", {})
        headers["Authorization"] = f"Bearer {self._access_token}"

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.request(
                method,
                url,
                headers=headers,
                **kwargs,
            )
            response.raise_for_status()
            return response.json()
