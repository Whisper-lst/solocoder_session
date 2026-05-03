from datetime import datetime
from typing import List, Optional
import httpx

from app.datasources.base import BaseDataSource
from app.models.datasource import (
    DataSourceConfig,
    QueryRequest,
    QueryResult,
    TimeSeries,
    DataPoint,
    LogQueryResult,
    LogLine
)


class PrometheusDataSource(BaseDataSource):
    """Prometheus 数据源适配器"""
    
    def __init__(self, config: DataSourceConfig):
        super().__init__(config)
        self.base_url = config.url.rstrip("/")
        self.timeout = httpx.Timeout(10.0, connect=5.0)
        
    async def _get_client(self) -> httpx.AsyncClient:
        headers = {"Content-Type": "application/json"}
        auth = None
        
        if self.config.basic_auth and self.config.basic_auth_user:
            auth = (self.config.basic_auth_user, self.config.basic_auth_password or "")
            
        return httpx.AsyncClient(
            base_url=self.base_url,
            headers=headers,
            auth=auth,
            timeout=self.timeout
        )
    
    async def test_connection(self) -> bool:
        try:
            async with await self._get_client() as client:
                response = await client.get("/api/v1/status/buildinfo")
                return response.status_code == 200
        except Exception:
            return False
    
    async def query(self, request: QueryRequest) -> QueryResult:
        try:
            params = {"query": request.query}
            
            if request.start_time and request.end_time:
                start_ts = request.start_time.timestamp()
                end_ts = request.end_time.timestamp()
                
                params["start"] = start_ts
                params["end"] = end_ts
                params["step"] = request.step or "15s"
                
                endpoint = "/api/v1/query_range"
            else:
                params["time"] = datetime.now().timestamp()
                endpoint = "/api/v1/query"
            
            async with await self._get_client() as client:
                response = await client.get(endpoint, params=params)
                data = response.json()
                
                if data.get("status") != "success":
                    return QueryResult(
                        success=False,
                        error=data.get("error", "Unknown error")
                    )
                
                time_series_list = self._parse_result(data.get("data", {}))
                
                return QueryResult(
                    success=True,
                    data=time_series_list
                )
                
        except Exception as e:
            return QueryResult(
                success=False,
                error=str(e)
            )
    
    def _parse_result(self, data: dict) -> List[TimeSeries]:
        result_type = data.get("resultType", "")
        result = data.get("result", [])
        
        time_series_list = []
        
        if result_type == "matrix":
            for item in result:
                metric = item.get("metric", {})
                values = item.get("values", [])
                
                name = metric.get("__name__", "")
                labels = {k: v for k, v in metric.items() if k != "__name__"}
                
                data_points = [
                    DataPoint(
                        timestamp=datetime.fromtimestamp(ts),
                        value=float(val)
                    )
                    for ts, val in values
                ]
                
                time_series_list.append(TimeSeries(
                    name=name,
                    labels=labels,
                    values=data_points
                ))
                
        elif result_type == "vector":
            for item in result:
                metric = item.get("metric", {})
                value = item.get("value", [])
                
                name = metric.get("__name__", "")
                labels = {k: v for k, v in metric.items() if k != "__name__"}
                
                if len(value) >= 2:
                    data_point = DataPoint(
                        timestamp=datetime.fromtimestamp(value[0]),
                        value=float(value[1])
                    )
                    
                    time_series_list.append(TimeSeries(
                        name=name,
                        labels=labels,
                        values=[data_point]
                    ))
        
        return time_series_list
    
    async def query_logs(self, request: QueryRequest) -> LogQueryResult:
        return LogQueryResult(
            success=False,
            error="Prometheus does not support log queries. Use Loki instead."
        )
    
    async def get_metric_names(self) -> List[str]:
        try:
            async with await self._get_client() as client:
                response = await client.get("/api/v1/label/__name__/values")
                data = response.json()
                
                if data.get("status") == "success":
                    return data.get("data", [])
                return []
        except Exception:
            return []
    
    async def get_label_names(self, metric_name: Optional[str] = None) -> List[str]:
        try:
            params = {}
            if metric_name:
                params["match[]"] = metric_name
                
            async with await self._get_client() as client:
                response = await client.get("/api/v1/labels", params=params)
                data = response.json()
                
                if data.get("status") == "success":
                    return data.get("data", [])
                return []
        except Exception:
            return []
    
    async def get_label_values(self, label_name: str, metric_name: Optional[str] = None) -> List[str]:
        try:
            params = {}
            if metric_name:
                params["match[]"] = metric_name
                
            async with await self._get_client() as client:
                response = await client.get(f"/api/v1/label/{label_name}/values", params=params)
                data = response.json()
                
                if data.get("status") == "success":
                    return data.get("data", [])
                return []
        except Exception:
            return []
