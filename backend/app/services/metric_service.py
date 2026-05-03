from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from sqlalchemy.sql.expression import text
from app.models.metric import MetricDefinition, MetricValue
from app.models.schemas import MetricCreate, MetricQuery
from app.core.database import get_redis
import json

class MetricService:
    """指标服务类，负责指标的记录、存储和查询"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.redis = get_redis()
    
    async def create_metric(self, metric_data: MetricCreate) -> Dict[str, Any]:
        """记录单个指标值"""
        # 首先检查指标定义是否存在
        result = await self.db.execute(
            select(MetricDefinition).where(MetricDefinition.name == metric_data.name)
        )
        definition = result.scalar_one_or_none()
        
        # 如果不存在，创建新的指标定义
        if not definition:
            definition = MetricDefinition(
                name=metric_data.name,
                type="gauge",
                unit=metric_data.unit,
                labels=list(metric_data.labels.keys()) if metric_data.labels else []
            )
            self.db.add(definition)
            await self.db.commit()
            await self.db.refresh(definition)
        
        # 创建指标值记录
        timestamp = metric_data.timestamp if metric_data.timestamp else datetime.utcnow()
        metric_value = MetricValue(
            metric_id=definition.id,
            value=metric_data.value,
            labels=metric_data.labels or {},
            timestamp=timestamp
        )
        self.db.add(metric_value)
        await self.db.commit()
        await self.db.refresh(metric_value)
        
        # 更新 Redis 缓存（用于实时指标）
        if self.redis:
            cache_key = f"metric:latest:{metric_data.name}"
            cache_data = {
                "value": metric_data.value,
                "labels": metric_data.labels,
                "timestamp": timestamp.isoformat()
            }
            await self.redis.setex(cache_key, 300, json.dumps(cache_data))
        
        return {
            "id": metric_value.id,
            "metric_id": definition.id,
            "name": metric_data.name,
            "value": metric_data.value,
            "labels": metric_data.labels,
            "timestamp": timestamp,
            "unit": metric_data.unit
        }
    
    async def create_metrics_batch(self, metrics_data: List[MetricCreate]) -> List[Dict[str, Any]]:
        """批量记录指标值"""
        results = []
        for metric_data in metrics_data:
            result = await self.create_metric(metric_data)
            results.append(result)
        return results
    
    async def get_metric_by_id(self, metric_id: int) -> Optional[Dict[str, Any]]:
        """根据 ID 获取指标值"""
        result = await self.db.execute(
            select(MetricValue).where(MetricValue.id == metric_id)
        )
        metric_value = result.scalar_one_or_none()
        
        if not metric_value:
            return None
        
        # 获取指标定义
        definition_result = await self.db.execute(
            select(MetricDefinition).where(MetricDefinition.id == metric_value.metric_id)
        )
        definition = definition_result.scalar_one_or_none()
        
        return {
            "id": metric_value.id,
            "metric_id": metric_value.metric_id,
            "name": definition.name if definition else None,
            "value": metric_value.value,
            "labels": metric_value.labels,
            "timestamp": metric_value.timestamp,
            "unit": definition.unit if definition else None
        }
    
    async def query_metrics(self, query: MetricQuery) -> Dict[str, Any]:
        """查询指标数据"""
        # 构建基础查询
        base_query = select(MetricValue, MetricDefinition).join(
            MetricDefinition, MetricValue.metric_id == MetricDefinition.id
        )
        
        conditions = []
        
        # 指标名称过滤
        if query.name:
            conditions.append(MetricDefinition.name == query.name)
        
        # 标签过滤
        if query.labels:
            for key, value in query.labels.items():
                conditions.append(MetricValue.labels[key].astext == value)
        
        # 时间范围过滤
        if query.start_time:
            conditions.append(MetricValue.timestamp >= query.start_time)
        if query.end_time:
            conditions.append(MetricValue.timestamp <= query.end_time)
        
        if conditions:
            base_query = base_query.where(and_(*conditions))
        
        # 排序
        base_query = base_query.order_by(desc(MetricValue.timestamp))
        
        # 执行查询
        result = await self.db.execute(base_query)
        rows = result.all()
        
        metrics = []
        for row in rows:
            metric_value = row.MetricValue
            definition = row.MetricDefinition
            metrics.append({
                "id": metric_value.id,
                "metric_id": metric_value.metric_id,
                "name": definition.name,
                "value": metric_value.value,
                "labels": metric_value.labels,
                "timestamp": metric_value.timestamp,
                "unit": definition.unit
            })
        
        # 如果需要聚合
        if query.aggregation and query.name:
            aggregated_data = await self._aggregate_metrics(
                query.name, query.aggregation, query.interval,
                query.start_time, query.end_time, query.labels
            )
            return {
                "metrics": metrics,
                "aggregated": aggregated_data,
                "total_count": len(metrics)
            }
        
        return {
            "metrics": metrics,
            "total_count": len(metrics)
        }
    
    async def _aggregate_metrics(
        self,
        metric_name: str,
        aggregation: str,
        interval: Optional[str],
        start_time: Optional[datetime],
        end_time: Optional[datetime],
        labels: Optional[Dict[str, str]]
    ) -> List[Dict[str, Any]]:
        """聚合指标数据"""
        # 首先获取指标定义
        def_result = await self.db.execute(
            select(MetricDefinition).where(MetricDefinition.name == metric_name)
        )
        definition = def_result.scalar_one_or_none()
        
        if not definition:
            return []
        
        # 构建聚合查询
        conditions = [MetricValue.metric_id == definition.id]
        
        if start_time:
            conditions.append(MetricValue.timestamp >= start_time)
        if end_time:
            conditions.append(MetricValue.timestamp <= end_time)
        if labels:
            for key, value in labels.items():
                conditions.append(MetricValue.labels[key].astext == value)
        
        # 确定聚合函数
        agg_funcs = {
            "sum": func.sum(MetricValue.value),
            "avg": func.avg(MetricValue.value),
            "min": func.min(MetricValue.value),
            "max": func.max(MetricValue.value),
            "count": func.count(MetricValue.value)
        }
        
        agg_func = agg_funcs.get(aggregation.lower(), func.avg(MetricValue.value))
        
        # 如果指定了时间间隔，按时间间隔分组
        if interval:
            # 简单实现：按小时分组
            query = select(
                func.date_trunc('hour', MetricValue.timestamp).label('time_bucket'),
                agg_func.label('aggregated_value')
            ).where(and_(*conditions)).group_by('time_bucket').order_by('time_bucket')
        else:
            # 不分组，返回单个聚合值
            query = select(
                agg_func.label('aggregated_value')
            ).where(and_(*conditions))
        
        result = await self.db.execute(query)
        rows = result.all()
        
        aggregated_data = []
        for row in rows:
            if interval:
                aggregated_data.append({
                    "time_bucket": row.time_bucket.isoformat() if row.time_bucket else None,
                    "value": float(row.aggregated_value) if row.aggregated_value else None
                })
            else:
                aggregated_data.append({
                    "value": float(row.aggregated_value) if row.aggregated_value else None
                })
        
        return aggregated_data
    
    async def get_all_metric_names(self) -> List[str]:
        """获取所有指标名称"""
        result = await self.db.execute(
            select(MetricDefinition.name).order_by(MetricDefinition.name)
        )
        names = result.scalars().all()
        return list(names)
    
    async def get_metric_definition(self, metric_name: str) -> Optional[Dict[str, Any]]:
        """获取指标定义"""
        result = await self.db.execute(
            select(MetricDefinition).where(MetricDefinition.name == metric_name)
        )
        definition = result.scalar_one_or_none()
        
        if not definition:
            return None
        
        return definition.to_dict()
    
    async def get_latest_metric_value(self, metric_name: str) -> Optional[Dict[str, Any]]:
        """获取最新的指标值（优先从 Redis 缓存获取）"""
        # 先尝试从 Redis 获取
        if self.redis:
            cache_key = f"metric:latest:{metric_name}"
            cached_data = await self.redis.get(cache_key)
            if cached_data:
                return json.loads(cached_data)
        
        # 从数据库获取最新值
        def_result = await self.db.execute(
            select(MetricDefinition).where(MetricDefinition.name == metric_name)
        )
        definition = def_result.scalar_one_or_none()
        
        if not definition:
            return None
        
        result = await self.db.execute(
            select(MetricValue)
            .where(MetricValue.metric_id == definition.id)
            .order_by(desc(MetricValue.timestamp))
            .limit(1)
        )
        metric_value = result.scalar_one_or_none()
        
        if not metric_value:
            return None
        
        return {
            "value": metric_value.value,
            "labels": metric_value.labels,
            "timestamp": metric_value.timestamp.isoformat(),
            "unit": definition.unit
        }
    
    async def delete_old_metrics(self, retention_days: int = 30) -> int:
        """删除超过保留期的旧指标数据"""
        cutoff_time = datetime.utcnow() - timedelta(days=retention_days)
        
        # 统计要删除的数量
        count_result = await self.db.execute(
            select(func.count(MetricValue.id))
            .where(MetricValue.timestamp < cutoff_time)
        )
        count = count_result.scalar()
        
        # 删除旧数据
        await self.db.execute(
            MetricValue.__table__.delete().where(MetricValue.timestamp < cutoff_time)
        )
        await self.db.commit()
        
        return count
