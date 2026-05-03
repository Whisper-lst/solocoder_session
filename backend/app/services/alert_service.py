from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
import httpx
from app.models.alert import AlertRule, AlertHistory
from app.models.schemas import (
    AlertRuleCreate, AlertRuleUpdate, AlertHistoryCreate,
    SQLQuery
)
from app.core.database import get_redis
from app.services.query_service import QueryService
import json
import asyncio
import logging

logger = logging.getLogger(__name__)


class AlertService:
    """警报服务类，负责警报规则管理、触发检查和通知发送"""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.redis = get_redis()
        self.query_service = QueryService(db)
        self.http_client = httpx.AsyncClient(timeout=10.0)
    
    async def close(self):
        """关闭 HTTP 客户端"""
        await self.http_client.aclose()
    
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
        
        logger.info(f"创建警报规则: {rule.name} (ID: {rule.id})")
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
        
        logger.info(f"更新警报规则: {rule.name} (ID: {rule.id})")
        return rule
    
    async def delete_alert_rule(self, rule_id: int) -> bool:
        """删除警报规则"""
        rule = await self.get_alert_rule_by_id(rule_id)
        if not rule:
            return False
        
        rule_name = rule.name
        await self.db.delete(rule)
        await self.db.commit()
        
        logger.info(f"删除警报规则: {rule_name} (ID: {rule_id})")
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
        
        logger.warning(f"触发警报: {history.title} (规则ID: {history.rule_id})")
        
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
        
        logger.info(f"解决警报: {history.title} (ID: {history_id})")
        return history
    
    async def check_alert_rule(self, rule: AlertRule) -> Optional[AlertHistory]:
        """检查警报规则是否触发 - 真实实现"""
        try:
            condition = rule.condition
            query = rule.query
            
            if not query or not condition:
                logger.warning(f"警报规则 {rule.name} 缺少查询或条件配置")
                return None
            
            # 执行真实的查询
            query_result = await self._execute_alert_query(query, condition)
            
            if query_result is None:
                logger.warning(f"警报规则 {rule.name} 查询返回空结果")
                return None
            
            # 评估条件
            condition_type = condition.get("type", "threshold")
            should_trigger = False
            current_value = query_result
            message = ""
            
            if condition_type == "threshold":
                operator = condition.get("operator", ">")
                threshold = condition.get("value", 0)
                
                should_trigger = self._evaluate_threshold_condition(
                    current_value, operator, threshold
                )
                
                message = (
                    f"警报规则 '{rule.name}' 已触发。当前值: {current_value}, "
                    f"阈值: {threshold}, 操作符: {operator}"
                )
                
            elif condition_type == "count":
                threshold = condition.get("value", 0)
                operator = condition.get("operator", ">")
                
                # 对于 count 类型，current_value 应该是查询结果的行数
                if isinstance(current_value, (list, tuple)):
                    count = len(current_value)
                elif isinstance(current_value, (int, float)):
                    count = int(current_value)
                else:
                    count = 0
                
                should_trigger = self._evaluate_threshold_condition(
                    count, operator, threshold
                )
                current_value = count
                
                message = (
                    f"警报规则 '{rule.name}' 已触发。当前计数: {count}, "
                    f"阈值: {threshold}, 操作符: {operator}"
                )
            
            elif condition_type == "expression":
                # 表达式类型：支持更复杂的条件
                expression = condition.get("expression", "")
                if expression:
                    should_trigger = self._evaluate_expression(expression, current_value)
                    message = (
                        f"警报规则 '{rule.name}' 已触发。表达式: {expression}, "
                        f"当前值: {current_value}"
                    )
            
            if should_trigger:
                # 检查是否在静默期内
                if self.redis:
                    silence_key = f"alert:silence:{rule.id}"
                    is_silenced = await self.redis.get(silence_key)
                    if is_silenced:
                        logger.info(f"警报规则 {rule.name} 处于静默期，跳过触发")
                        return None
                
                # 创建警报历史
                history_data = AlertHistoryCreate(
                    rule_id=rule.id,
                    title=f"警报触发: {rule.name}",
                    message=message,
                    severity=rule.severity,
                    status="firing",
                    labels={
                        "rule_name": rule.name,
                        "severity": rule.severity,
                        "rule_id": str(rule.id)
                    },
                    annotations={
                        "query": query,
                        "current_value": str(current_value),
                        "condition": json.dumps(condition, ensure_ascii=False)
                    }
                )
                
                return await self.create_alert_history(history_data)
            
            return None
            
        except Exception as e:
            logger.error(f"检查警报规则失败: {str(e)}", exc_info=True)
            return None
    
    async def _execute_alert_query(
        self, 
        query: str, 
        condition: Dict[str, Any]
    ) -> Any:
        """执行警报查询 - 真实实现"""
        try:
            # 使用 QueryService 执行查询
            sql_query = SQLQuery(
                query=query,
                parameters={},
                limit=1000,
                timeout=30
            )
            
            result = await self.query_service.execute_query(sql_query)
            
            if not result.rows or len(result.rows) == 0:
                return None
            
            # 根据条件类型处理结果
            condition_type = condition.get("type", "threshold")
            
            if condition_type == "threshold":
                # 阈值类型：返回第一行第一列的值
                if result.rows and len(result.rows) > 0:
                    first_row = result.rows[0]
                    if first_row and len(first_row) > 0:
                        value = first_row[0]
                        # 尝试转换为数字
                        try:
                            if isinstance(value, str):
                                return float(value)
                            return float(value)
                        except (ValueError, TypeError):
                            return value
                return None
            
            elif condition_type == "count":
                # 计数类型：返回行数
                return len(result.rows)
            
            elif condition_type == "expression":
                # 表达式类型：返回完整结果
                return result.rows
            
            else:
                # 默认返回第一行
                return result.rows[0] if result.rows else None
                
        except Exception as e:
            logger.error(f"执行警报查询失败: {str(e)}", exc_info=True)
            return None
    
    def _evaluate_threshold_condition(
        self, 
        current_value: Any, 
        operator: str, 
        threshold: float
    ) -> bool:
        """评估阈值条件"""
        try:
            # 尝试转换为数字
            if isinstance(current_value, str):
                current_value = float(current_value)
            
            if not isinstance(current_value, (int, float)):
                logger.warning(f"无法比较非数字类型: {type(current_value)}")
                return False
            
            operator_map = {
                ">": lambda a, b: a > b,
                ">=": lambda a, b: a >= b,
                "<": lambda a, b: a < b,
                "<=": lambda a, b: a <= b,
                "==": lambda a, b: a == b,
                "!=": lambda a, b: a != b,
                "=": lambda a, b: a == b,
                "<>": lambda a, b: a != b
            }
            
            evaluator = operator_map.get(operator)
            if evaluator:
                return evaluator(current_value, threshold)
            
            logger.warning(f"不支持的操作符: {operator}")
            return False
            
        except Exception as e:
            logger.error(f"评估条件失败: {str(e)}", exc_info=True)
            return False
    
    def _evaluate_expression(self, expression: str, current_value: Any) -> bool:
        """评估表达式条件 - 安全实现"""
        try:
            # 安全的表达式评估
            # 只允许简单的比较操作
            safe_operators = ['>', '<', '>=', '<=', '==', '!=']
            
            # 替换变量占位符
            if isinstance(current_value, (int, float)):
                expression = expression.replace('{value}', str(current_value))
            
            # 简单的安全检查
            dangerous_keywords = ['__import__', 'eval', 'exec', 'compile', 'open', 'os.', 'sys.']
            for keyword in dangerous_keywords:
                if keyword in expression.lower():
                    logger.warning(f"检测到危险表达式: {expression}")
                    return False
            
            # 使用 ast 解析来验证表达式安全性
            import ast
            try:
                tree = ast.parse(expression, mode='eval')
                # 检查是否只包含安全的节点类型
                safe_nodes = (
                    ast.Expression, ast.Compare, ast.BinOp, ast.UnaryOp,
                    ast.Num, ast.Str, ast.Constant, ast.Name, ast.Load,
                    ast.Gt, ast.GtE, ast.Lt, ast.LtE, ast.Eq, ast.NotEq,
                    ast.And, ast.Or, ast.Not
                )
                
                for node in ast.walk(tree):
                    if not isinstance(node, safe_nodes):
                        logger.warning(f"表达式包含不安全的节点类型: {type(node)}")
                        return False
                
                # 安全评估
                result = eval(compile(tree, '<string>', 'eval'), {"__builtins__": {}}, {})
                return bool(result)
                
            except SyntaxError as e:
                logger.error(f"表达式语法错误: {str(e)}")
                return False
                
        except Exception as e:
            logger.error(f"评估表达式失败: {str(e)}", exc_info=True)
            return False
    
    async def _send_notification(self, history: AlertHistory):
        """发送警报通知 - 真实实现"""
        channels = []
        
        rule = await self.get_alert_rule_by_id(history.rule_id)
        if rule and rule.notification_channels:
            channels = rule.notification_channels
        
        if not channels:
            logger.info(f"警报 {history.title} 没有配置通知渠道")
            return
        
        for channel in channels:
            channel_type = channel.get("type")
            try:
                if channel_type == "webhook":
                    await self._send_webhook_notification(channel, history)
                elif channel_type == "email":
                    await self._send_email_notification(channel, history)
                elif channel_type == "slack":
                    await self._send_slack_notification(channel, history)
                elif channel_type == "dingtalk":
                    await self._send_dingtalk_notification(channel, history)
                elif channel_type == "wechat":
                    await self._send_wechat_notification(channel, history)
                
                # 记录通知发送历史到 Redis
                if self.redis:
                    notification_key = f"alert:notifications:{history.id}"
                    notification_data = {
                        "channel_type": channel_type,
                        "sent_at": datetime.utcnow().isoformat(),
                        "history_id": history.id,
                        "success": True
                    }
                    await self.redis.rpush(notification_key, json.dumps(notification_data))
                    
            except Exception as e:
                logger.error(f"发送 {channel_type} 通知失败: {str(e)}", exc_info=True)
                
                # 记录失败的通知
                if self.redis:
                    notification_key = f"alert:notifications:{history.id}"
                    notification_data = {
                        "channel_type": channel_type,
                        "sent_at": datetime.utcnow().isoformat(),
                        "history_id": history.id,
                        "success": False,
                        "error": str(e)
                    }
                    await self.redis.rpush(notification_key, json.dumps(notification_data))
    
    async def _send_webhook_notification(self, channel: Dict[str, Any], history: AlertHistory):
        """发送 Webhook 通知 - 真实实现"""
        webhook_url = channel.get("url")
        if not webhook_url:
            logger.warning("Webhook URL 未配置")
            return
        
        method = channel.get("method", "POST").upper()
        headers = channel.get("headers", {"Content-Type": "application/json"})
        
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
            "created_at": history.created_at.isoformat() if history.created_at else None,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        try:
            if method == "POST":
                response = await self.http_client.post(
                    webhook_url,
                    json=payload,
                    headers=headers
                )
            elif method == "GET":
                response = await self.http_client.get(
                    webhook_url,
                    params=payload,
                    headers=headers
                )
            else:
                logger.warning(f"不支持的 HTTP 方法: {method}")
                return
            
            if response.status_code >= 200 and response.status_code < 300:
                logger.info(f"Webhook 通知发送成功: {webhook_url}")
            else:
                logger.warning(f"Webhook 通知发送失败，状态码: {response.status_code}, 响应: {response.text}")
                
        except httpx.TimeoutException:
            logger.error(f"Webhook 通知超时: {webhook_url}")
            raise
        except httpx.HTTPError as e:
            logger.error(f"Webhook HTTP 错误: {str(e)}")
            raise
    
    async def _send_email_notification(self, channel: Dict[str, Any], history: AlertHistory):
        """发送邮件通知"""
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart
        
        to_emails = channel.get("to", [])
        if not to_emails:
            logger.warning("邮件收件人未配置")
            return
        
        smtp_host = channel.get("host", "localhost")
        smtp_port = channel.get("port", 25)
        smtp_user = channel.get("user", "")
        smtp_password = channel.get("password", "")
        from_email = channel.get("from", "alert@localhost")
        use_ssl = channel.get("ssl", False)
        use_tls = channel.get("tls", False)
        
        subject = f"[{history.severity.upper()}] {history.title}"
        
        html_body = f"""
        <html>
        <body>
            <h2 style="color: {self._get_severity_color(history.severity)}">{history.title}</h2>
            <p><strong>严重程度:</strong> {history.severity}</p>
            <p><strong>状态:</strong> {history.status}</p>
            <p><strong>消息:</strong></p>
            <blockquote style="background: #f5f5f5; padding: 10px; border-left: 4px solid #409EFF;">
                {history.message}
            </blockquote>
            <p><strong>触发时间:</strong> {history.created_at}</p>
            <hr>
            <p style="color: #999; font-size: 12px;">这是一封自动发送的告警邮件，请勿回复。</p>
        </body>
        </html>
        """
        
        try:
            msg = MIMEMultipart()
            msg['From'] = from_email
            msg['To'] = ', '.join(to_emails)
            msg['Subject'] = subject
            
            msg.attach(MIMEText(html_body, 'html', 'utf-8'))
            
            if use_ssl:
                server = smtplib.SMTP_SSL(smtp_host, smtp_port)
            else:
                server = smtplib.SMTP(smtp_host, smtp_port)
                if use_tls:
                    server.starttls()
            
            if smtp_user and smtp_password:
                server.login(smtp_user, smtp_password)
            
            server.sendmail(from_email, to_emails, msg.as_string())
            server.quit()
            
            logger.info(f"邮件通知发送成功: {', '.join(to_emails)}")
            
        except Exception as e:
            logger.error(f"发送邮件失败: {str(e)}", exc_info=True)
            raise
    
    async def _send_slack_notification(self, channel: Dict[str, Any], history: AlertHistory):
        """发送 Slack 通知"""
        webhook_url = channel.get("webhook_url") or channel.get("url")
        if not webhook_url:
            logger.warning("Slack Webhook URL 未配置")
            return
        
        slack_message = {
            "text": f"*警报触发: {history.title}*",
            "attachments": [
                {
                    "color": self._get_severity_color(history.severity),
                    "blocks": [
                        {
                            "type": "section",
                            "fields": [
                                {"type": "mrkdwn", "text": f"*严重程度:*\n{history.severity.upper()}"},
                                {"type": "mrkdwn", "text": f"*状态:*\n{history.status}"}
                            ]
                        },
                        {
                            "type": "section",
                            "text": {
                                "type": "mrkdwn",
                                "text": f"*消息:*\n{history.message}"
                            }
                        },
                        {
                            "type": "context",
                            "elements": [
                                {
                                    "type": "mrkdwn",
                                    "text": f"触发时间: {history.created_at}"
                                }
                            ]
                        }
                    ]
                }
            ]
        }
        
        try:
            response = await self.http_client.post(
                webhook_url,
                json=slack_message
            )
            
            if response.status_code >= 200 and response.status_code < 300:
                logger.info("Slack 通知发送成功")
            else:
                logger.warning(f"Slack 通知发送失败，状态码: {response.status_code}")
                
        except Exception as e:
            logger.error(f"发送 Slack 通知失败: {str(e)}", exc_info=True)
            raise
    
    async def _send_dingtalk_notification(self, channel: Dict[str, Any], history: AlertHistory):
        """发送钉钉通知"""
        webhook_url = channel.get("webhook_url") or channel.get("url")
        if not webhook_url:
            logger.warning("钉钉 Webhook URL 未配置")
            return
        
        secret = channel.get("secret")
        
        # 构建消息
        dingtalk_message = {
            "msgtype": "markdown",
            "markdown": {
                "title": f"[{history.severity.upper()}] {history.title}",
                "text": f"""
#### {history.title}
> **严重程度**: {history.severity}
> **状态**: {history.status}
> **消息**: {history.message}
> **触发时间**: {history.created_at}
"""
            }
        }
        
        # 如果有 secret，添加签名
        if secret:
            import time
            import hmac
            import hashlib
            import base64
            import urllib.parse
            
            timestamp = str(round(time.time() * 1000))
            string_to_sign = f"{timestamp}\n{secret}"
            hmac_code = hmac.new(
                secret.encode('utf-8'),
                string_to_sign.encode('utf-8'),
                digestmod=hashlib.sha256
            ).digest()
            sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
            
            webhook_url = f"{webhook_url}&timestamp={timestamp}&sign={sign}"
        
        try:
            response = await self.http_client.post(
                webhook_url,
                json=dingtalk_message
            )
            
            result = response.json()
            if result.get("errcode") == 0:
                logger.info("钉钉通知发送成功")
            else:
                logger.warning(f"钉钉通知发送失败: {result.get('errmsg')}")
                
        except Exception as e:
            logger.error(f"发送钉钉通知失败: {str(e)}", exc_info=True)
            raise
    
    async def _send_wechat_notification(self, channel: Dict[str, Any], history: AlertHistory):
        """发送企业微信通知"""
        webhook_url = channel.get("webhook_url") or channel.get("url")
        if not webhook_url:
            logger.warning("企业微信 Webhook URL 未配置")
            return
        
        wechat_message = {
            "msgtype": "markdown",
            "markdown": {
                "content": f"""
## {history.title}
> **严重程度**: <font color="{self._get_severity_color(history.severity)}">{history.severity}</font>
> **状态**: {history.status}
> **消息**: {history.message}
> **触发时间**: {history.created_at}
"""
            }
        }
        
        try:
            response = await self.http_client.post(
                webhook_url,
                json=wechat_message
            )
            
            result = response.json()
            if result.get("errcode") == 0:
                logger.info("企业微信通知发送成功")
            else:
                logger.warning(f"企业微信通知发送失败: {result.get('errmsg')}")
                
        except Exception as e:
            logger.error(f"发送企业微信通知失败: {str(e)}", exc_info=True)
            raise
    
    def _get_severity_color(self, severity: str) -> str:
        """根据严重程度获取颜色"""
        color_map = {
            "critical": "#FF0000",
            "error": "#F56C6C",
            "warning": "#FFA500",
            "info": "#409EFF",
            "debug": "#909399"
        }
        return color_map.get(severity.lower(), "#909399")
    
    async def run_alert_checker(self):
        """运行警报检查器（定期检查所有启用的规则）"""
        rules = await self.get_all_alert_rules(enabled_only=True)
        
        logger.info(f"开始检查 {len(rules)} 个启用的警报规则")
        
        for rule in rules:
            try:
                now = datetime.utcnow()
                should_check = True
                
                if rule.last_check:
                    time_since_last_check = (now - rule.last_check).total_seconds()
                    if time_since_last_check < rule.check_interval:
                        should_check = False
                
                if should_check:
                    await self.check_alert_rule(rule)
                    
                    rule.last_check = now
                    await self.db.commit()
                    
            except Exception as e:
                logger.error(f"检查警报规则 {rule.name} 失败: {str(e)}", exc_info=True)
        
        logger.info("警报规则检查完成")
    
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
        count_result = await self.db.execute(
            select(func.count(AlertHistory.id))
            .where(and_(
                AlertHistory.created_at >= start_time,
                AlertHistory.created_at <= end_time
            ))
        )
        total_alerts = count_result.scalar() or 0
        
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
