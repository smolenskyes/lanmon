import asyncio
import aio_pika
import json
import logging
from datetime import datetime
from app.config import settings
from app.services.rule_engine import RuleEngine
from app.schemas import RuleEvaluationRequest

logger = logging.getLogger(__name__)

class MetricsConsumer:
    """Consumer for metrics from RabbitMQ for rule evaluation"""
    
    def __init__(self, rule_engine: RuleEngine):
        self.rule_engine = rule_engine
        self.is_consuming = False
        self.connection = None
        self.channel = None
        self.metrics_processed = 0
    
    async def start(self):
        """Start consuming metrics"""
        if self.is_consuming:
            return
        
        try:
            # Connect to RabbitMQ
            self.connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            self.channel = await self.connection.channel()
            
            # Set prefetch count
            await self.channel.set_qos(prefetch_count=20)
            
            # Declare queue
            queue = await self.channel.declare_queue("metrics", durable=True)
            
            # Start consuming
            await queue.consume(self._process_metric_message)
            
            self.is_consuming = True
            logger.info("Metrics consumer started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start metrics consumer: {str(e)}")
            raise
    
    async def stop(self):
        """Stop consuming metrics"""
        self.is_consuming = False
        
        if self.connection:
            await self.connection.close()
        
        logger.info("Metrics consumer stopped")
    
    async def _process_metric_message(self, message: aio_pika.IncomingMessage):
        """Process incoming metric message"""
        async with message.process():
            try:
                message_body = message.body.decode()
                metric_data = json.loads(message_body)
                
                # Extract device_id and metrics
                device_id = metric_data.get("device_id")
                metrics = metric_data.get("metrics", {})
                timestamp = datetime.fromisoformat(metric_data.get("timestamp"))
                
                if not device_id:
                    logger.warning("Missing device_id in metric data")
                    return
                
                # Process system metrics
                if metrics.get("system"):
                    await self._evaluate_system_metrics(device_id, metrics["system"], timestamp)
                
                # Process interface metrics
                if metrics.get("interfaces"):
                    await self._evaluate_interface_metrics(device_id, metrics["interfaces"], timestamp)
                
                # Process performance metrics
                if metrics.get("performance"):
                    await self._evaluate_performance_metrics(device_id, metrics["performance"], timestamp)
                
                self.metrics_processed += 1
                
                if self.metrics_processed % 100 == 0:
                    logger.debug(f"Processed {self.metrics_processed} metrics")
                
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in metric message: {str(e)}")
            except Exception as e:
                logger.error(f"Error processing metric message: {str(e)}")
    
    async def _evaluate_system_metrics(self, device_id: int, system_metrics: dict, timestamp: datetime):
        """Evaluate system metrics against rules"""
        for metric_name, metric_value in system_metrics.items():
            if metric_value is not None:
                evaluation_request = RuleEvaluationRequest(
                    device_id=device_id,
                    metric_name=f"system.{metric_name}",
                    metric_value=float(metric_value),
                    timestamp=timestamp
                )
                
                await self.rule_engine.evaluate_metric(evaluation_request)
    
    async def _evaluate_interface_metrics(self, device_id: int, interface_metrics: dict, timestamp: datetime):
        """Evaluate interface metrics against rules"""
        for interface_name, metrics in interface_metrics.items():
            for metric_name, metric_value in metrics.items():
                if metric_value is not None and metric_name not in ["index"]:
                    evaluation_request = RuleEvaluationRequest(
                        device_id=device_id,
                        metric_name=f"interface.{interface_name}.{metric_name}",
                        metric_value=float(metric_value),
                        timestamp=timestamp
                    )
                    
                    await self.rule_engine.evaluate_metric(evaluation_request)
    
    async def _evaluate_performance_metrics(self, device_id: int, performance_metrics: dict, timestamp: datetime):
        """Evaluate performance metrics against rules"""
        for component, metrics in performance_metrics.items():
            for metric_name, metric_value in metrics.items():
                if metric_value is not None:
                    evaluation_request = RuleEvaluationRequest(
                        device_id=device_id,
                        metric_name=f"performance.{component}.{metric_name}",
                        metric_value=float(metric_value),
                        timestamp=timestamp
                    )
                    
                    await self.rule_engine.evaluate_metric(evaluation_request)