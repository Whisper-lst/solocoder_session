from datetime import datetime
from typing import List, Optional, Dict, Any
from bson.objectid import ObjectId
from app.core.database import get_mongodb
from app.models.schemas import LogEntryCreate, LogEntry, LogQuery

class LogService:
    """日志服务类，负责日志的收集、存储和查询"""
    
    def __init__(self):
        self.db = get_mongodb()
        self.collection = self.db.logs if self.db else None
    
    async def create_log(self, log_data: LogEntryCreate) -> LogEntry:
        """创建单条日志记录"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        log_dict = log_data.model_dump()
        log_dict["timestamp"] = datetime.utcnow()
        
        result = await self.collection.insert_one(log_dict)
        log_dict["id"] = str(result.inserted_id)
        
        return LogEntry(**log_dict)
    
    async def create_logs_batch(self, logs_data: List[LogEntryCreate]) -> List[LogEntry]:
        """批量创建日志记录"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        logs_dict = []
        timestamp = datetime.utcnow()
        
        for log_data in logs_data:
            log_dict = log_data.model_dump()
            log_dict["timestamp"] = timestamp
            logs_dict.append(log_dict)
        
        result = await self.collection.insert_many(logs_dict)
        
        created_logs = []
        for i, inserted_id in enumerate(result.inserted_ids):
            logs_dict[i]["id"] = str(inserted_id)
            created_logs.append(LogEntry(**logs_dict[i]))
        
        return created_logs
    
    async def get_log_by_id(self, log_id: str) -> Optional[LogEntry]:
        """根据 ID 获取日志记录"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        try:
            log = await self.collection.find_one({"_id": ObjectId(log_id)})
            if log:
                log["id"] = str(log["_id"])
                del log["_id"]
                return LogEntry(**log)
        except Exception:
            pass
        
        return None
    
    async def query_logs(self, query: LogQuery) -> Dict[str, Any]:
        """查询日志记录"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        filter_query = {}
        
        # 构建查询条件
        if query.level:
            filter_query["level"] = query.level
        
        if query.source:
            filter_query["source"] = {"$regex": query.source, "$options": "i"}
        
        if query.tags and len(query.tags) > 0:
            filter_query["tags"] = {"$in": query.tags}
        
        if query.start_time or query.end_time:
            time_filter = {}
            if query.start_time:
                time_filter["$gte"] = query.start_time
            if query.end_time:
                time_filter["$lte"] = query.end_time
            filter_query["timestamp"] = time_filter
        
        if query.search_text:
            filter_query["message"] = {"$regex": query.search_text, "$options": "i"}
        
        # 统计总数
        total_count = await self.collection.count_documents(filter_query)
        
        # 查询数据
        cursor = self.collection.find(filter_query)
        cursor = cursor.sort("timestamp", -1)
        cursor = cursor.skip(query.offset).limit(query.limit)
        
        logs = []
        async for log in cursor:
            log["id"] = str(log["_id"])
            del log["_id"]
            logs.append(LogEntry(**log))
        
        return {
            "logs": logs,
            "total_count": total_count,
            "offset": query.offset,
            "limit": query.limit
        }
    
    async def delete_log(self, log_id: str) -> bool:
        """删除日志记录"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        try:
            result = await self.collection.delete_one({"_id": ObjectId(log_id)})
            return result.deleted_count > 0
        except Exception:
            return False
    
    async def delete_logs_by_time_range(self, start_time: datetime, end_time: datetime) -> int:
        """根据时间范围删除日志"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        result = await self.collection.delete_many({
            "timestamp": {
                "$gte": start_time,
                "$lte": end_time
            }
        })
        
        return result.deleted_count
    
    async def get_log_levels_distribution(self, start_time: datetime, end_time: datetime) -> Dict[str, int]:
        """获取日志级别分布统计"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        pipeline = [
            {
                "$match": {
                    "timestamp": {
                        "$gte": start_time,
                        "$lte": end_time
                    }
                }
            },
            {
                "$group": {
                    "_id": "$level",
                    "count": {"$sum": 1}
                }
            }
        ]
        
        results = {}
        async for doc in self.collection.aggregate(pipeline):
            results[doc["_id"]] = doc["count"]
        
        return results
    
    async def get_log_sources(self, limit: int = 100) -> List[str]:
        """获取所有日志来源"""
        if not self.collection:
            raise RuntimeError("MongoDB 连接未初始化")
        
        sources = await self.collection.distinct("source")
        return sources[:limit] if limit else sources

log_service = LogService()
