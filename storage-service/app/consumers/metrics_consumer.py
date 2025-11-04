import asyncio
import aio_pika
import json
import logging
from datetime import datetime
from sqlalchemy.orm import Session
from app.database import get_db
from app.config import settings
from app.services.metrics_service import MetricsService

logger = logging.getLogger(__name__)

class MetricsConsumer:
    """Consumer for metrics from RabbitMQ"""
    
    def __init__(self):
        self.is_consuming = False
        self.connection = None
        self.channel = None
        self.db_session = None
        self.metrics_service = None
    
    async def start(self):
        """Start consuming metrics"""
        if self.is_consuming:
            return
        
        try:
            # Initialize database session
            self.db_session = next(get_db())
            self.metrics_service = MetricsService(self.db_session)
            
            # Connect to RabbitMQ
            self.connection = await aio_pika.connect_robust(settings.RABBITMQ_URL)
            self.channel = await self.connection.channel()
            
            # Set prefetch count
            await self.channel.set_qos(prefetch_count=10)
            
            # Declare queue
            queue = await self.channel.declare_queue("metrics", durable=True)
            
            # Start consuming
            await queue.consume(self._process_message)
            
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
        
        if self.db_session:
            self.db_session.close()
        
        logger.info("Metrics consumer stopped")
    
    async def _process_message(self, message: aio_pika.IncomingMessage):
        """Process incoming metric message"""
        async with message.process():
            try:
                message_body = message.body.decode()
                metric_data = json.loads(message_body)
                
                await self._store_metric(metric_data)
                
                logger.debug(f"Processed metric for device {metric_data.get('device_id')}")
                
            except json.JSONDecodeError as e:
                logger.error(f"Invalid JSON in message: {str(e)}")
            except Exception as e:
                logger.error(f"Error processing message: {str(e)}")
    
    async def _store_metric(self, metric_data: dict):
        """Store metric in database"""
        try:
            # Extract device_id and metrics from message
            device_id = metric_data.get("device_id")
            metrics = metric_data.get("metrics", {})
            timestamp = datetime.fromisoformat(metric_data.get("timestamp"))
            
            if not device_id:
                logger.warning("Missing device_id in metric data")
                return
            
            # Store system metrics
            if metrics.get("system"):
                for metric_name, metric_value in metrics["system"].items():
                    if metric_value is not None:
                        self.metrics_service.store_metric({
                            "device_id": device_id,
                            "metric_name": f"system.{metric_name}",
                            "metric_value": float(metric_value) if isinstance(metric_value, (int, float)) else 0,
                            "metric_type": "gauge",
                            "timestamp": timestamp
                        })
            
            # Store interface metrics
            if metrics.get("interfaces"):
                for if_name, if_metrics in metrics["interfaces"].items():
                    for metric_name, metric_value in if_metrics.items():
                        if metric_value is not None and metric_name not in ["index"]:
                            self.metrics_service.store_metric({
                                "device_id": device_id,
                                "metric_name": f"interface.{if_name}.{metric_name}",
                                "metric_value": float(metric_value) if isinstance(metric_value, (int, float)) else 0,
                                "metric_type": "gauge",
                                "labels": {"interface": if_name},
                                "timestamp": timestamp
                            })
            
            # Store network metrics
            if metrics.get("network"):
                for protocol, protocol_metrics in metrics["network"].items():
                    for metric_name, metric_value in protocol_metrics.items():
                        if metric_value is not None:
                            self.metrics_service.store_metric({
                                "device_id": device_id,
                                "metric_name": f"network.{protocol}.{metric_name}",
                                "metric_value": float(metric_value) if isinstance(metric_value, (int, float)) else 0,
                                "metric_type": "counter",
                                "timestamp": timestamp
                            })
            
            # Store performance metrics
            if metrics.get("performance"):
                for component, component_metrics in metrics["performance"].items():
                    for metric_name, metric_value in component_metrics.items():
                        if metric_value is not None:
                            self.metrics_service.store_metric({
                                "device_id": device_id,
                                "metric_name": f"performance.{component}.{metric_name}",
                                "metric_value": float(metric_value) if isinstance(metric_value, (int, float)) else 0,
                                "metric_type": "gauge",
                                "timestamp": timestamp
                            })
            
            # Commit all changes
            self.db_session.commit()
            
        except Exception as e:
            logger.error(f"Error storing metric: {str(e)}")
            self.db_session.rollback()