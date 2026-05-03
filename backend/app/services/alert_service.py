from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from app.models.alert import AlertRule, AlertHistory
from app.models.schemas import AlertRuleCreate, AlertRuleUpdate, AlertHistoryCreate
from app.core.database import get_redis
import json
import asyncio

class AlertService:
    """警报服务类，负责警报规则管理、触发检查和通知发送"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.redis = get_redis()
    
    async def create_alert_rule(self, rule_data: AlertRuleCreate) -> AlertRule:
        """创建警报规则"""
        rule = AlertRule(
            name=rule_data.name,
            description=rule_data.description,
            query=rule_data.query,
            condition=rule_data.condition,
            severity=rule_data.severity,
            enabled=rule_data.enabled,
            notification_channels=rule_data.notification_channels,
            check_interval=rule_data.check_interval
        )
        
        self.db.add(rule)
        await self.db.commit()
        await self.db.refresh(rule)
        
        return rule
    
    async def get_alert_rule_by_id(self, rule_id: int) -> Optional[AlertRule]:
        """根据 ID 获取警报规则"""
        result = await self.db.execute(
            select(AlertRule).where(AlertRule.id == rule_id)
        )
        return result.scalar_one_or_none()
    
    async def get_all_alert_rules(self, enabled_only: bool = False) -> List[AlertRule]:
        """获取所有警报规则"""
        query = select(AlertRule)
        if enabled_only:
            query = query.where(AlertRule.enabled == True)
        query = query.order_by(desc(AlertRule.created_at))
        
        result = await self.db.execute(query)
        return result.scalars().all()
    
    async def update_alert_rule(self, rule_id: int, rule_data: AlertRuleUpdate) -> Optional[AlertRule]:
        """更新警报规则"""
        rule = await self.get_alert_rule_by_id(rule_id)
        if not rule:
            return None
        
        update_data = rule_data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(rule, key, value)
        
        rule.updated_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(rule)
        
        return rule
    
    async def delete_alert_rule(self, rule_id: int) -> bool:
        """删除警报规则"""
        rule = await self.get_alert_rule_by_id(rule_id)
        if not rule:
            return False
        
        await self.db.delete(rule)
        await self.db.commit()
        
        return True
    
    async def create_alert_history(self, history_data: AlertHistoryCreate) -> AlertHistory:
        """创建警报历史记录"""
        history = AlertHistory(
            rule_id=history_data.rule_id,
            title=history_data.title,
            message=history_data.message,
            severity=history_data.severity,
            status=history_data.status,
            labels=history_data.labels,
            annotations=history_data.annotations,
            starts_at=datetime.utcnow()
        )
        
        self.db.add(history)
        await self.db.commit()
        await self.db.refresh(history)
        
        # 发送通知
        await self._send_notification(history)
        
        return history
    
    async def get_alert_history(
        self,
        rule_id: Optional[int] = None,
        status: Optional[str] = None,
        severity: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """获取警报历史记录"""
        query = select(AlertHistory)
        
        conditions = []
        if rule_id:
            conditions.append(AlertHistory.rule_id == rule_id)
        if status:
            conditions.append(AlertHistory.status == status)
        if severity:
            conditions.append(AlertHistory.severity == severity)
        if start_time:
            conditions.append(AlertHistory.created_at >= start_time)
        if end_time:
            conditions.append(AlertHistory.created_at <= end_time)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        # 统计总数
        count_query = select(func.count(AlertHistory.id)).select_from(query.subquery())
        count_result = await self.db.execute(count_query)
        total_count = count_result.scalar()
        
        # 查询数据
        query = query.order_by(desc(AlertHistory.created_at)).offset(offset).limit(limit)
        result = await self.db.execute(query)
        histories = result.scalars().all()
        
        return {
            "histories": histories,
            "total_count": total_count,
            "offset": offset,
            "limit": limit
        }
    
    async def resolve_alert(self, history_id: int) -> Optional[AlertHistory]:
        """标记警报为已解决"""
        result = await self.db.execute(
            select(AlertHistory).where(AlertHistory.id == history_id)
        )
        history = result.scalar_one_or_none()
        
        if not history:
            return None
        
        history.status = "resolved"
        history.ends_at = datetime.utcnow()
        
        await self.db.commit()
        await self.db.refresh(history)
        
        return history
    
    async def check_alert_rule(self, rule: AlertRule) -> Optional[AlertHistory]:
        """检查警报规则是否触发"""
        try:
            # 这里应该执行规则的查询并评估条件
            # 简化实现：检查规则的 condition 条件
            
            condition = rule.condition
            query = rule.query
            
            # 模拟查询和条件评估
            # 实际实现中应该使用 query_service 执行查询
            # 这里做简化处理
            
            # 获取当前时间
            now = datetime.utcnow()
            
            # 检查条件
            # 条件格式示例：{"type": "threshold", "operator": ">", "value": 100}
            condition_type = condition.get("type", "threshold")
            
            if condition_type == "threshold":
                operator = condition.get("operator", ">")
                threshold = condition.get("value", 0)
                
                # 模拟查询结果
                # 实际应该执行 SQL 查询获取实际值
                # 这里我们假设查询返回一个示例值
                current_value = await self._get_query_result(query)
                
                # 评估条件
                should_trigger = False
                if operator == ">":
                    should_trigger = current_value > threshold
                elif operator == ">=":
                    should_trigger = current_value >= threshold
                elif operator == "<":
                    should_trigger = current_value < threshold
                elif operator == "<=":
                    should_trigger = current_value <= threshold
                elif operator == "==":
                    should_trigger = current_value == threshold
                elif operator == "!=":
                    should_trigger = current_value != threshold
                
                if should_trigger:
                    # 创建警报历史
                    history_data = AlertHistoryCreate(
                        rule_id=rule.id,
                        title=f"警报触发: {rule.name}",
                        message=f"警报规则 '{rule.name}' 已触发。当前值: {current_value}, 阈值: {threshold}, 操作符: {operator}",
                        severity=rule.severity,
                        status="firing",
                        labels={
                            "rule_name": rule.name,
                            "severity": rule.severity
                        },
                        annotations={
                            "query": query,
                            "current_value": current_value,
                            "threshold": threshold,
                            "operator": operator
                        }
                    )
                    
                    return await self.create_alert_history(history_data)
            
            elif condition_type == "count":
                # 计数类型的条件
                threshold = condition.get("value", 0)
                operator = condition.get("operator", ">")
                
                # 模拟计数查询
                count = await self._get_count_result(query)
                
                should_trigger = False
                if operator == ">":
                    should_trigger = count > threshold
                elif operator == ">=":
                    should_trigger = count >= threshold
                elif operator == "<":
                    should_trigger = count < threshold
                elif operator == "<=":
                    should_trigger = count <= threshold
                
                if should_trigger:
                    history_data = AlertHistoryCreate(
                        rule_id=rule.id,
                        title=f"警报触发: {rule.name}",
                        message=f"警报规则 '{rule.name}' 已触发。当前计数: {count}, 阈值: {threshold}",
                        severity=rule.severity,
                        status="firing",
                        labels={
                            "rule_name": rule.name,
                            "severity": rule.severity
                        },
                        annotations={
                            "query": query,
                            "current_count": count,
                            "threshold": threshold
                        }
                    )
                    
                    return await self.create_alert_history(history_data)
            
            return None
            
        except Exception as e:
            # 记录错误但不抛出异常
            print(f"检查警报规则失败: {str(e)}")
            return None
    
    async def _get_query_result(self, query: str) -> float:
        """模拟执行查询并返回结果"""
        # 简化实现：随机返回一个值
        # 实际应该使用 query_service 执行 SQL 查询
        import random
        return random.uniform(0, 200)
    
    async def _get_count_result(self, query: str) -> int:
        """模拟执行计数查询并返回结果"""
        import random
        return random.randint(0, 100)
    
    async def _send_notification(self, history: AlertHistory):
        """发送警报通知"""
        # 这里应该实现实际的通知发送逻辑
        # 支持多种通知渠道：邮件、短信、Webhook、Slack 等
        
        channels = []
        
        # 获取规则的通知渠道
        rule = await self.get_alert_rule_by_id(history.rule_id)
        if rule and rule.notification_channels:
            channels = rule.notification_channels
        
        for channel in channels:
            channel_type = channel.get("type")
            
            if channel_type == "webhook":
                await self._send_webhook_notification(channel, history)
            elif channel_type == "email":
                await self._send_email_notification(channel, history)
            elif channel_type == "slack":
                await self._send_slack_notification(channel, history)
            
            # 记录通知发送历史到 Redis
            if self.redis:
                notification_key = f"alert:notifications:{history.id}"
                notification_data = {
                    "channel_type": channel_type,
                    "sent_at": datetime.utcnow().isoformat(),
                    "history_id": history.id
                }
                await self.redis.rpush(notification_key, json.dumps(notification_data))
    
    async def _send_webhook_notification(self, channel: Dict[str, Any], history: AlertHistory):
        """发送 Webhook 通知"""
        webhook_url = channel.get("url")
        if not webhook_url:
            return
        
        # 构建通知 payload
        payload = {
            "alert_id": history.id,
            "rule_id": history.rule_id,
            "title": history.title,
            "message": history.message,
            "severity": history.severity,
            "status": history.status,
            "labels": history.labels,
            "annotations": history.annotations,
            "starts_at": history.starts_at.isoformat() if history.starts_at else None,
            "created_at": history.created_at.isoformat() if history.created_at else None
        }
        
        # 实际实现中应该使用 httpx 发送 HTTP POST 请求
        # 这里做简化处理
        print(f"发送 Webhook 通知到 {webhook_url}: {json.dumps(payload, ensure_ascii=False)}")
    
    async def _send_email_notification(self, channel: Dict[str, Any], history: AlertHistory):
        """发送邮件通知"""
        to_emails = channel.get("to", [])
        if not to_emails:
            return
        
        # 实际实现中应该使用 smtplib 或邮件服务发送邮件
        print(f"发送邮件通知到 {', '.join(to_emails)}: {history.title}")
    
    async def _send_slack_notification(self, channel: Dict[str, Any], history: AlertHistory):
        """发送 Slack 通知"""
        webhook_url = channel.get("webhook_url")
        if not webhook_url:
            return
        
        # 构建 Slack 消息格式
        slack_message = {
            "text": f"*警报触发: {history.title}*",
            "attachments": [
                {
                    "color": self._get_severity_color(history.severity),
                    "fields": [
                        {"title": "严重程度", "value": history.severity, "short": True},
                        {"title": "状态", "value": history.status, "short": True},
                        {"title": "消息", "value": history.message, "short": False}
                    ]
                }
            ]
        }
        
        # 实际实现中应该发送到 Slack Webhook
        print(f"发送 Slack 通知: {json.dumps(slack_message, ensure_ascii=False)}")
    
    def _get_severity_color(self, severity: str) -> str:
        """根据严重程度获取颜色"""
        color_map = {
            "critical": "#FF0000",
            "error": "#FF4444",
            "warning": "#FFA500",
            "info": "#3498DB",
            "debug": "#95A5A6"
        }
        return color_map.get(severity.lower(), "#95A5A6")
    
    async def run_alert_checker(self):
        """运行警报检查器（定期检查所有启用的规则）"""
        # 获取所有启用的规则
        rules = await self.get_all_alert_rules(enabled_only=True)
        
        for rule in rules:
            # 检查是否需要检查（根据检查间隔）
            now = datetime.utcnow()
            should_check = True
            
            if rule.last_check:
                time_since_last_check = (now - rule.last_check).total_seconds()
                if time_since_last_check < rule.check_interval:
                    should_check = False
            
            if should_check:
                # 检查规则
                await self.check_alert_rule(rule)
                
                # 更新最后检查时间
                rule.last_check = now
                await self.db.commit()
    
    async def get_active_alerts(self) -> List[AlertHistory]:
        """获取当前活跃的警报"""
        result = await self.db.execute(
            select(AlertHistory)
            .where(AlertHistory.status == "firing")
            .order_by(desc(AlertHistory.created_at))
        )
        return result.scalars().all()
    
    async def get_alert_stats(self, start_time: datetime, end_time: datetime) -> Dict[str, Any]:
        """获取警报统计信息"""
        # 统计总数
        count_result = await self.db.execute(
            select(func.count(AlertHistory.id))
            .where(and_(
                AlertHistory.created_at >= start_time,
                AlertHistory.created_at <= end_time
            ))
        )
        total_alerts = count_result.scalar() or 0
        
        # 按严重程度统计
        severity_result = await self.db.execute(
            select(AlertHistory.severity, func.count(AlertHistory.id).label("count"))
            .where(and_(
                AlertHistory.created_at >= start_time,
                AlertHistory.created_at <= end_time
            ))
            .group_by(AlertHistory.severity)
        )
        
        severity_stats = {}
        for row in severity_result:
            severity_stats[row.severity] = row.count
        
        # 按状态统计
        status_result = await self.db.execute(
            select(AlertHistory.status, func.count(AlertHistory.id).label("count"))
            .where(and_(
                AlertHistory.created_at >= start_time,
                AlertHistory.created_at <= end_time
            ))
            .group_by(AlertHistory.status)
        )
        
        status_stats = {}
        for row in status_result:
            status_stats[row.status] = row.count
        
        return {
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "total_alerts": total_alerts,
            "severity_distribution": severity_stats,
            "status_distribution": status_stats
        }
