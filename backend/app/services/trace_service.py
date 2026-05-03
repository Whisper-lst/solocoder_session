from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from bson.objectid import ObjectId
from app.core.database import get_mongodb
from app.models.schemas import SpanCreate, Span, TraceQuery

class TraceService:
    """追踪服务类，负责分布式追踪的收集、存储和查询"""
    
    def __init__(self):
        self.db = get_mongodb()
        self.collection = self.db.spans if self.db else None
    
    async def create_span(self, span_data: SpanCreate) -> Span:
        """创建单个追踪跨度"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        span_dict = span_data.model_dump()
        
        # 计算持续时间（微秒）
        if span_dict.get("end_time") and span_dict.get("start_time"):
            duration = (span_dict["end_time"] - span_dict["start_time"]).total_seconds() * 1_000_000
            span_dict["duration"] = duration
        else:
            span_dict["duration"] = None
        
        result = await self.collection.insert_one(span_dict)
        span_dict["id"] = str(result.inserted_id)
        
        return Span(**span_dict)
    
    async def create_spans_batch(self, spans_data: List[SpanCreate]) -> List[Span]:
        """批量创建追踪跨度"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        spans_dict = []
        for span_data in spans_data:
            span_dict = span_data.model_dump()
            
            # 计算持续时间
            if span_dict.get("end_time") and span_dict.get("start_time"):
                duration = (span_dict["end_time"] - span_dict["start_time"]).total_seconds() * 1_000_000
                span_dict["duration"] = duration
            else:
                span_dict["duration"] = None
            
            spans_dict.append(span_dict)
        
        result = await self.collection.insert_many(spans_dict)
        
        created_spans = []
        for i, inserted_id in enumerate(result.inserted_ids):
            spans_dict[i]["id"] = str(inserted_id)
            created_spans.append(Span(**spans_dict[i]))
        
        return created_spans
    
    async def get_span_by_id(self, span_id: str) -> Optional[Span]:
        """根据 ID 获取跨度"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        try:
            span = await self.collection.find_one({"_id": ObjectId(span_id)})
            if span:
                span["id"] = str(span["_id"])
                del span["_id"]
                return Span(**span)
        except Exception:
            pass
        
        return None
    
    async def get_trace_by_id(self, trace_id: str) -> Dict[str, Any]:
        """根据追踪 ID 获取完整的追踪信息"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        # 获取该追踪的所有跨度
        cursor = self.collection.find({"trace_id": trace_id})
        cursor = cursor.sort("start_time", 1)
        
        spans = []
        start_time = None
        end_time = None
        
        async for span in cursor:
            span["id"] = str(span["_id"])
            del span["_id"]
            spans.append(Span(**span))
            
            # 计算追踪的时间范围
            if not start_time or span["start_time"] < start_time:
                start_time = span["start_time"]
            if span.get("end_time") and (not end_time or span["end_time"] > end_time):
                end_time = span["end_time"]
        
        # 构建树形结构
        span_tree = self._build_span_tree(spans)
        
        # 计算总持续时间
        total_duration = None
        if start_time and end_time:
            total_duration = (end_time - start_time).total_seconds() * 1_000_000
        
        return {
            "trace_id": trace_id,
            "spans": spans,
            "span_tree": span_tree,
            "start_time": start_time,
            "end_time": end_time,
            "total_duration": total_duration,
            "span_count": len(spans)
        }
    
    def _build_span_tree(self, spans: List[Span]) -> List[Dict[str, Any]]:
        """构建跨度树形结构"""
        span_map = {}
        root_spans = []
        
        # 先将所有跨度放入字典
        for span in spans:
            span_dict = span.model_dump()
            span_dict["children"] = []
            span_map[span.span_id] = span_dict
        
        # 构建父子关系
        for span in spans:
            span_dict = span_map[span.span_id]
            if span.parent_span_id and span.parent_span_id in span_map:
                span_map[span.parent_span_id]["children"].append(span_dict)
            else:
                root_spans.append(span_dict)
        
        return root_spans
    
    async def query_traces(self, query: TraceQuery) -> Dict[str, Any]:
        """查询追踪信息"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        filter_query = {}
        
        # 构建查询条件
        if query.trace_id:
            filter_query["trace_id"] = query.trace_id
        
        # 服务名称过滤（从 attributes 中提取）
        if query.service:
            filter_query["attributes.service.name"] = query.service
        
        # 操作名称过滤
        if query.operation:
            filter_query["name"] = {"$regex": query.operation, "$options": "i"}
        
        # 时间范围过滤
        if query.start_time or query.end_time:
            time_filter = {}
            if query.start_time:
                time_filter["$gte"] = query.start_time
            if query.end_time:
                time_filter["$lte"] = query.end_time
            filter_query["start_time"] = time_filter
        
        # 持续时间过滤
        if query.min_duration or query.max_duration:
            duration_filter = {}
            if query.min_duration:
                duration_filter["$gte"] = query.min_duration
            if query.max_duration:
                duration_filter["$lte"] = query.max_duration
            filter_query["duration"] = duration_filter
        
        # 状态过滤
        if query.status:
            if query.status.lower() == "error":
                filter_query["status.code"] = {"$ne": 0}
            else:
                filter_query["status.code"] = 0
        
        # 获取唯一的 trace_id 列表
        pipeline = [
            {"$match": filter_query},
            {"$group": {"_id": "$trace_id", "count": {"$sum": 1}}},
            {"$sort": {"_id": -1}},
            {"$limit": query.limit}
        ]
        
        trace_ids = []
        async for doc in self.collection.aggregate(pipeline):
            trace_ids.append(doc["_id"])
        
        # 获取每个追踪的详细信息
        traces = []
        for trace_id in trace_ids:
            trace_info = await self.get_trace_by_id(trace_id)
            traces.append(trace_info)
        
        # 统计总数
        count_pipeline = [
            {"$match": filter_query},
            {"$group": {"_id": "$trace_id"}},
            {"$count": "total"}
        ]
        
        total_count = 0
        async for doc in self.collection.aggregate(count_pipeline):
            total_count = doc.get("total", 0)
        
        return {
            "traces": traces,
            "total_count": total_count,
            "limit": query.limit
        }
    
    async def get_trace_services(self) -> List[str]:
        """获取所有服务名称"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        services = await self.collection.distinct("attributes.service.name")
        return [s for s in services if s]
    
    async def get_trace_operations(self, service: Optional[str] = None) -> List[str]:
        """获取所有操作名称"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        filter_query = {}
        if service:
            filter_query["attributes.service.name"] = service
        
        cursor = self.collection.find(filter_query, {"name": 1, "_id": 0})
        operations = set()
        async for doc in cursor:
            if doc.get("name"):
                operations.add(doc["name"])
        
        return sorted(list(operations))
    
    async def delete_trace(self, trace_id: str) -> int:
        """删除指定追踪的所有跨度"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        result = await self.collection.delete_many({"trace_id": trace_id})
        return result.deleted_count
    
    async def delete_old_traces(self, retention_days: int = 30) -> int:
        """删除超过保留期的旧追踪数据"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        cutoff_time = datetime.utcnow() - timedelta(days=retention_days)
        
        result = await self.collection.delete_many({
            "start_time": {"$lt": cutoff_time}
        })
        
        return result.deleted_count
    
    async def get_trace_stats(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """获取追踪统计信息"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        # 统计追踪总数
        total_traces_pipeline = [
            {"$match": {"start_time": {"$gte": start_time, "$lte": end_time}}},
            {"$group": {"_id": "$trace_id"}},
            {"$count": "total"}
        ]
        
        total_traces = 0
        async for doc in self.collection.aggregate(total_traces_pipeline):
            total_traces = doc.get("total", 0)
        
        # 统计跨度总数
        total_spans = await self.collection.count_documents({
            "start_time": {"$gte": start_time, "$lte": end_time}
        })
        
        # 统计错误追踪数
        error_traces_pipeline = [
            {
                "$match": {
                    "start_time": {"$gte": start_time, "$lte": end_time},
                    "status.code": {"$ne": 0}
                }
            },
            {"$group": {"_id": "$trace_id"}},
            {"$count": "total"}
        ]
        
        error_traces = 0
        async for doc in self.collection.aggregate(error_traces_pipeline):
            error_traces = doc.get("total", 0)
        
        # 计算平均持续时间
        duration_stats_pipeline = [
            {
                "$match": {
                    "start_time": {"$gte": start_time, "$lte": end_time},
                    "duration": {"$exists": True, "$ne": None}
                }
            },
            {
                "$group": {
                    "_id": None,
                    "avg_duration": {"$avg": "$duration"},
                    "min_duration": {"$min": "$duration"},
                    "max_duration": {"$max": "$duration"}
                }
            }
        ]
        
        avg_duration = None
        min_duration = None
        max_duration = None
        
        async for doc in self.collection.aggregate(duration_stats_pipeline):
            avg_duration = doc.get("avg_duration")
            min_duration = doc.get("min_duration")
            max_duration = doc.get("max_duration")
        
        return {
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "total_traces": total_traces,
            "total_spans": total_spans,
            "error_traces": error_traces,
            "error_rate": round((error_traces / total_traces * 100), 2) if total_traces > 0 else 0,
            "avg_duration_μs": avg_duration,
            "min_duration_μs": min_duration,
            "max_duration_μs": max_duration
        }
