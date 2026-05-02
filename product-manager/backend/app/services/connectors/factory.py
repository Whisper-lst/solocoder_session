from typing import Any, Optional

from app.services.connectors.base import BaseConnector
from app.services.connectors.stripe_connector import StripeConnector
from app.services.connectors.hubspot_connector import HubSpotConnector
from app.services.connectors.zendesk_connector import ZendeskConnector


SUPPORTED_CONNECTORS = {
    "stripe": StripeConnector,
    "hubspot": HubSpotConnector,
    "zendesk": ZendeskConnector,
}


class ConnectorFactory:
    """数据源连接器工厂"""

    @staticmethod
    def get_connector(
        source_type: str,
        credentials: dict[str, Any],
        config: Optional[dict[str, Any]] = None,
    ) -> BaseConnector:
        """
        根据数据源类型获取对应的连接器

        Args:
            source_type: 数据源类型 (stripe, hubspot, zendesk 等)
            credentials: 认证凭证
            config: 可选配置

        Returns:
            BaseConnector 实例
        """
        connector_class = SUPPORTED_CONNECTORS.get(source_type)

        if not connector_class:
            raise ValueError(
                f"Unsupported data source type: {source_type}. "
                f"Supported types: {list(SUPPORTED_CONNECTORS.keys())}"
            )

        return connector_class(credentials=credentials, config=config)

    @staticmethod
    def get_supported_source_types() -> list[str]:
        """获取支持的数据源类型列表"""
        return list(SUPPORTED_CONNECTORS.keys())

    @staticmethod
    def is_supported(source_type: str) -> bool:
        """检查数据源类型是否被支持"""
        return source_type in SUPPORTED_CONNECTORS


connector_factory = ConnectorFactory()
