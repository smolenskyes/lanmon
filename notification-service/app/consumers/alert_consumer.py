import asyncio
import aio_pika
import json
import logging
from app.config import settings
from app.services.rule_engine import RuleEngine

logger = logging.getLogger(__name__)

class AlertConsumer:
    """Consumer for alert messages from RabbitMQ"""
    
    def __init__(self, rule_engine: RuleEngine):
        self.rule_engine = rule_engine
        self.is_consuming = False
        self.connection = None
        self.channel = None
    
    async def start(self):
        """Start consuming alerts"""
        if self.is_consuming:
            return
        
        try:
            # Connect to RabbitMQ
            self.connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            self.channel = await self.connection.channel()
            
            # Set prefetch count
            await self.channel.set_qos(prefetch_count=10)
            
            # Declare queue
            queue = await self.channel.declare_queue("alerts", durable=True)
            
            # Start consuming
            await queue.consume(self._process_alert_message)
            
            self.is_consuming = True
            logger.info("Alert consumer started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start alert consumer: {str(e)}")
            raise
    
    async def stop(self):
        """Stop consuming alerts"""
        self.is_consuming = False
        
        if self.connection:
            await self.connection.close()
        
        logger.info("Alert consumer stopped")
    
    async def _process_alert_message(self, message: aio_pika.IncomingMessage):
        """Process incoming alert message"""
        async with message.process():
            try:
                message_body = message.body.decode()
                alert_data = json.loads(message_body)
                
                # Process the alert (could be from external systems)
                await self._handle_external_alert(alert_data)
                
                logger.debug(f"Processed external alert: {alert_data.get('type')}")
                
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in alert message: {str(e)}")
            except Exception as e:
                logger.error(f"Error processing alert message: {str(e)}")
    
    async def _handle_external_alert(self, alert_data: dict):
        """Handle alerts from external systems"""
        # This would process alerts that come from other systems
        # For now, we'll just log them
        alert_type = alert_data.get("type", "unknown")
        severity = alert_data.get("severity", "info")
        message = alert_data.get("message", "")
        
        logger.info(f"External alert received - Type: {alert_type}, Severity: {severity}, Message: {message}")