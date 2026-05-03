from datetime import datetime
from typing import List, Dict, Any, Optional
import re
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select, func
from sqlalchemy.sql import Select
from app.core.database import get_mongodb, get_redis
from app.models.metric import MetricDefinition, MetricValue
from app.models.alert import AlertRule, AlertHistory
from app.models.dashboard import Dashboard
from app.models.schemas import SQLQuery, QueryResult
import json

class QueryService:
    """查询服务类，支持基于 SQL 的查询语言接口"""
    
    # 允许的表名和对应的数据源
    ALLOWED_TABLES = {
        "logs": "mongodb",
        "metrics": "postgresql",
        "metric_values": "postgresql",
        "metric_definitions": "postgresql",
        "traces": "mongodb",
        "spans": "mongodb",
        "alert_rules": "postgresql",
        "alert_history": "postgresql",
        "dashboards": "postgresql"
    }
    
    # 允许的聚合函数
    ALLOWED_AGGREGATIONS = ["COUNT", "SUM", "AVG", "MIN", "MAX", "FIRST", "LAST"]
    
    def __init__(self, db: Optional[AsyncSession] = None):
        self.postgres_db = db
        self.mongodb = get_mongodb()
        self.redis = get_redis()
    
    async def execute_query(self, query: SQLQuery) -> QueryResult:
        """执行 SQL 查询"""
        start_time = datetime.utcnow()
        
        # 解析 SQL 查询
        parsed = self._parse_sql(query.query)
        
        # 验证查询
        self._validate_query(parsed)
        
        # 根据数据源执行查询
        data_source = self.ALLOWED_TABLES.get(parsed["table"])
        
        if data_source == "mongodb":
            result = await self._execute_mongodb_query(parsed, query)
        elif data_source == "postgresql":
            result = await self._execute_postgresql_query(parsed, query)
        else:
            raise ValueError(f"不支持的数据源: {data_source}")
        
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        
        return QueryResult(
            columns=result["columns"],
            rows=result["rows"],
            row_count=len(result["rows"]),
            execution_time=execution_time
        )
    
    def _parse_sql(self, sql: str) -> Dict[str, Any]:
        """简单的 SQL 解析器"""
        sql = sql.strip()
        
        # 基本的正则表达式解析
        # 这是一个简化的解析器，不是完整的 SQL 解析器
        
        parsed = {
            "select": [],
            "table": None,
            "where": [],
            "group_by": [],
            "order_by": [],
            "limit": None,
            "is_aggregation": False
        }
        
        # 提取 SELECT 部分
        select_match = re.match(r"SELECT\s+(.+?)\s+FROM\s+(\w+)", sql, re.IGNORECASE | re.DOTALL)
        if select_match:
            select_cols = select_match.group(1).strip()
            parsed["table"] = select_match.group(2).strip().lower()
            
            # 解析 SELECT 列
            if select_cols == "*":
                parsed["select"] = ["*"]
            else:
                # 分割列，处理聚合函数
                cols = []
                for col in select_cols.split(","):
                    col = col.strip()
                    # 检查是否是聚合函数
                    for agg in self.ALLOWED_AGGREGATIONS:
                        if col.upper().startswith(f"{agg}(") and col.endswith(")"):
                            parsed["is_aggregation"] = True
                            break
                    cols.append(col)
                parsed["select"] = cols
        
        # 提取 WHERE 部分
        where_match = re.search(r"WHERE\s+(.+?)(?:GROUP\s+BY|ORDER\s+BY|LIMIT|$)", sql, re.IGNORECASE | re.DOTALL)
        if where_match:
            where_clause = where_match.group(1).strip()
            # 简单解析 WHERE 条件
            parsed["where"] = self._parse_where_clause(where_clause)
        
        # 提取 GROUP BY
        group_match = re.search(r"GROUP\s+BY\s+(.+?)(?:ORDER\s+BY|LIMIT|$)", sql, re.IGNORECASE | re.DOTALL)
        if group_match:
            parsed["group_by"] = [g.strip() for g in group_match.group(1).split(",")]
        
        # 提取 ORDER BY
        order_match = re.search(r"ORDER\s+BY\s+(.+?)(?:LIMIT|$)", sql, re.IGNORECASE | re.DOTALL)
        if order_match:
            parsed["order_by"] = [o.strip() for o in order_match.group(1).split(",")]
        
        # 提取 LIMIT
        limit_match = re.search(r"LIMIT\s+(\d+)", sql, re.IGNORECASE)
        if limit_match:
            parsed["limit"] = int(limit_match.group(1))
        
        return parsed
    
    def _parse_where_clause(self, where_clause: str) -> List[Dict[str, Any]]:
        """解析 WHERE 子句"""
        conditions = []
        
        # 简单解析，支持 AND 连接的条件
        # 这是一个简化的解析器
        
        # 分割 AND 条件
        parts = re.split(r"\s+AND\s+", where_clause, flags=re.IGNORECASE)
        
        for part in parts:
            part = part.strip()
            # 解析比较操作符
            match = re.match(r"(\w+)\s*(=|!=|<>|<|>|<=|>=|LIKE|IN)\s*(.+)", part, re.IGNORECASE)
            if match:
                field = match.group(1).strip()
                operator = match.group(2).strip().upper()
                value = match.group(3).strip()
                
                # 处理字符串值
                if (value.startswith("'") and value.endswith("'")) or \
                   (value.startswith('"') and value.endswith('"')):
                    value = value[1:-1]
                # 处理数字值
                elif re.match(r"^\d+(\.\d+)?$", value):
                    value = float(value) if "." in value else int(value)
                # 处理 IN 子句
                elif operator == "IN" and value.startswith("(") and value.endswith(")"):
                    value = [v.strip().strip("'\"") for v in value[1:-1].split(",")]
                
                conditions.append({
                    "field": field,
                    "operator": operator,
                    "value": value
                })
        
        return conditions
    
    def _validate_query(self, parsed: Dict[str, Any]):
        """验证查询是否合法"""
        # 检查表名是否允许
        if not parsed["table"] or parsed["table"] not in self.ALLOWED_TABLES:
            raise ValueError(f"不允许查询的表: {parsed['table']}")
        
        # 检查是否有危险操作
        dangerous_keywords = ["DROP", "DELETE", "UPDATE", "INSERT", "ALTER", "CREATE", "TRUNCATE"]
        for keyword in dangerous_keywords:
            if keyword in parsed.get("select", []) or any(keyword in str(c) for c in parsed.get("where", [])):
                raise ValueError(f"不允许执行的操作: {keyword}")
    
    async def _execute_mongodb_query(self, parsed: Dict[str, Any], query: SQLQuery) -> Dict[str, Any]:
        """在 MongoDB 上执行查询"""
        if not self.mongodb:
            raise RuntimeError("MongoDB 连接未初始化")
        
        # 确定集合名
        collection_name = parsed["table"]
        if collection_name == "traces":
            collection_name = "spans"
        
        collection = self.mongodb[collection_name]
        
        # 构建查询过滤器
        filter_query = self._build_mongodb_filter(parsed["where"])
        
        # 构建投影（选择的列）
        projection = None
        if parsed["select"] and parsed["select"] != ["*"]:
            projection = {}
            for col in parsed["select"]:
                # 排除聚合函数
                if not any(col.upper().startswith(f"{agg}(") for agg in self.ALLOWED_AGGREGATIONS):
                    projection[col] = 1
        
        # 执行查询
        cursor = collection.find(filter_query, projection)
        
        # 排序
        if parsed["order_by"]:
            sort_list = []
            for order in parsed["order_by"]:
                parts = order.split()
                field = parts[0]
                direction = 1  # ASC
                if len(parts) > 1 and parts[1].upper() == "DESC":
                    direction = -1
                sort_list.append((field, direction))
            cursor = cursor.sort(sort_list)
        
        # 限制数量
        limit = parsed["limit"] or query.limit
        if limit:
            cursor = cursor.limit(limit)
        
        # 获取结果
        rows = []
        columns = set()
        
        async for doc in cursor:
            # 转换 ObjectId 为字符串
            if "_id" in doc:
                doc["_id"] = str(doc["_id"])
                # 重命名为 id
                doc["id"] = doc.pop("_id")
            
            row = []
            if parsed["select"] == ["*"]:
                # 返回所有列
                for key, value in doc.items():
                    columns.add(key)
                    row.append(self._serialize_value(value))
            else:
                # 返回指定列
                for col in parsed["select"]:
                    # 处理简单列名
                    if col in doc:
                        columns.add(col)
                        row.append(self._serialize_value(doc[col]))
                    else:
                        row.append(None)
            
            rows.append(row)
        
        # 确定列顺序
        if parsed["select"] == ["*"]:
            columns_list = sorted(list(columns))
        else:
            columns_list = [col for col in parsed["select"] if col in columns or col == "*"]
        
        return {
            "columns": columns_list,
            "rows": rows
        }
    
    def _build_mongodb_filter(self, conditions: List[Dict[str, Any]]) -> Dict[str, Any]:
        """构建 MongoDB 查询过滤器"""
        filter_query = {}
        
        for condition in conditions:
            field = condition["field"]
            operator = condition["operator"]
            value = condition["value"]
            
            if operator == "=":
                filter_query[field] = value
            elif operator == "!=" or operator == "<>":
                filter_query[field] = {"$ne": value}
            elif operator == ">":
                filter_query[field] = {"$gt": value}
            elif operator == "<":
                filter_query[field] = {"$lt": value}
            elif operator == ">=":
                filter_query[field] = {"$gte": value}
            elif operator == "<=":
                filter_query[field] = {"$lte": value}
            elif operator == "LIKE":
                # 转换 LIKE 为正则表达式
                regex_pattern = value.replace("%", ".*").replace("_", ".")
                filter_query[field] = {"$regex": regex_pattern, "$options": "i"}
            elif operator == "IN":
                filter_query[field] = {"$in": value}
        
        return filter_query
    
    async def _execute_postgresql_query(self, parsed: Dict[str, Any], query: SQLQuery) -> Dict[str, Any]:
        """在 PostgreSQL 上执行查询"""
        if not self.postgres_db:
            raise RuntimeError("PostgreSQL 连接未初始化")
        
        # 构建安全的 SQL 查询
        # 注意：这里使用参数化查询来防止 SQL 注入
        
        # 确定表名对应的模型
        table_mapping = {
            "metrics": "metric_values",
            "metric_values": "metric_values",
            "metric_definitions": "metric_definitions",
            "alert_rules": "alert_rules",
            "alert_history": "alert_history",
            "dashboards": "dashboards"
        }
        
        actual_table = table_mapping.get(parsed["table"], parsed["table"])
        
        # 构建基础查询
        select_cols = ", ".join(parsed["select"]) if parsed["select"] != ["*"] else "*"
        
        sql_text = f"SELECT {select_cols} FROM {actual_table}"
        
        # 添加 WHERE 条件
        params = {}
        if parsed["where"]:
            where_clauses = []
            for i, condition in enumerate(parsed["where"]):
                field = condition["field"]
                operator = condition["operator"]
                value = condition["value"]
                
                param_name = f"param_{i}"
                
                if operator == "LIKE":
                    where_clauses.append(f"{field} LIKE :{param_name}")
                    params[param_name] = value
                elif operator == "IN":
                    placeholders = ", ".join([f":{param_name}_{j}" for j in range(len(value))])
                    where_clauses.append(f"{field} IN ({placeholders})")
                    for j, v in enumerate(value):
                        params[f"{param_name}_{j}"] = v
                else:
                    # 转换操作符
                    op_map = {"=": "=", "!=": "!=", "<>": "!=", ">": ">", "<": "<", ">=": ">=", "<=": "<="}
                    sql_op = op_map.get(operator, "=")
                    where_clauses.append(f"{field} {sql_op} :{param_name}")
                    params[param_name] = value
            
            sql_text += " WHERE " + " AND ".join(where_clauses)
        
        # 添加 GROUP BY
        if parsed["group_by"]:
            sql_text += " GROUP BY " + ", ".join(parsed["group_by"])
        
        # 添加 ORDER BY
        if parsed["order_by"]:
            sql_text += " ORDER BY " + ", ".join(parsed["order_by"])
        
        # 添加 LIMIT
        limit = parsed["limit"] or query.limit
        if limit:
            sql_text += f" LIMIT {limit}"
        
        # 执行查询
        try:
            result = await self.postgres_db.execute(text(sql_text), params)
            rows = result.fetchall()
            
            # 获取列名
            columns = result.keys()
            
            # 转换结果
            serialized_rows = []
            for row in rows:
                serialized_row = [self._serialize_value(val) for val in row]
                serialized_rows.append(serialized_row)
            
            return {
                "columns": list(columns),
                "rows": serialized_rows
            }
        except Exception as e:
            raise ValueError(f"查询执行失败: {str(e)}")
    
    def _serialize_value(self, value: Any) -> Any:
        """序列化值为 JSON 兼容格式"""
        if value is None:
            return None
        elif isinstance(value, datetime):
            return value.isoformat()
        elif isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False)
        else:
            return value
    
    async def get_query_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """获取查询历史（从 Redis）"""
        if not self.redis:
            return []
        
        # 从 Redis 获取最近的查询
        history_key = "query:history"
        history = await self.redis.lrange(history_key, 0, limit - 1)
        
        return [json.loads(h) for h in history]
    
    async def save_query_history(self, query: str, result: QueryResult):
        """保存查询历史到 Redis"""
        if not self.redis:
            return
        
        history_entry = {
            "query": query,
            "timestamp": datetime.utcnow().isoformat(),
            "row_count": result.row_count,
            "execution_time": result.execution_time
        }
        
        history_key = "query:history"
        await self.redis.lpush(history_key, json.dumps(history_entry))
        # 只保留最近 1000 条
        await self.redis.ltrim(history_key, 0, 999)
