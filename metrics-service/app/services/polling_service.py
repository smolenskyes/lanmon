import asyncio
import aio_pika
import logging
from typing import Dict, List, Any
from sqlalchemy.orm import Session
from datetime import datetime
from app.database import get_db
from app.config import settings
from app.models import Device, DeviceMetric, PollingJob
from app.collectors.snmp_collector import SNMPCollector
from app.utils.rabbitmq_client import RabbitMQClient

logger = logging.getLogger(__name__)

class PollingService:
    """Service for polling network devices and collecting metrics"""
    
    def __init__(self):
        self.is_running = False
        self.polling_tasks = {}
        self.rabbitmq_client = None
        self.db_session = None
    
    async def start(self):
        """Start the polling service"""
        if self.is_running:
            logger.warning("Polling service is already running")
            return
        
        logger.info("Starting polling service...")
        
        try:
            # Initialize RabbitMQ client
            self.rabbitmq_client = RabbitMQClient(settings.RABBITMQ_URL)
            await self.rabbitmq_client.connect()
            
            # Get database session
            self.db_session = next(get_db())
            
            self.is_running = True
            
            # Start polling all active devices
            await self._start_polling_all_devices()
            
            logger.info("Polling service started successfully")
            
        except Exception as e:
            logger.error(f"Failed to start polling service: {str(e)}")
            self.is_running = False
            raise
    
    async def stop(self):
        """Stop the polling service"""
        if not self.is_running:
            return
        
        logger.info("Stopping polling service...")
        
        self.is_running = False
        
        # Cancel all polling tasks
        for device_id, task in self.polling_tasks.items():
            if not task.done():
                task.cancel()
        
        self.polling_tasks.clear()
        
        # Close RabbitMQ connection
        if self.rabbitmq_client:
            await self.rabbitmq_client.close()
        
        # Close database session
        if self.db_session:
            self.db_session.close()
        
        logger.info("Polling service stopped")
    
    async def _start_polling_all_devices(self):
        """Start polling for all active devices"""
        try:
            devices = self.db_session.query(Device).filter(Device.is_active == True).all()
            
            for device in devices:
                await self._start_polling_device(device)
                
            logger.info(f"Started polling for {len(devices)} devices")
            
        except Exception as e:
            logger.error(f"Error starting device polling: {str(e)}")
    
    async def _start_polling_device(self, device: Device):
        """Start polling for a specific device"""
        if device.id in self.polling_tasks:
            logger.warning(f"Polling already running for device {device.id}")
            return
        
        task = asyncio.create_task(self._poll_device_loop(device))
        self.polling_tasks[device.id] = task
        
        logger.info(f"Started polling for device {device.ip_address}")
    
    async def _poll_device_loop(self, device: Device):
        """Main polling loop for a device"""
        while self.is_running and device.id in self.polling_tasks:
            try:
                await self._poll_device(device)
                
                # Wait for the next polling interval
                await asyncio.sleep(device.polling_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in polling loop for device {device.ip_address}: {str(e)}")
                await asyncio.sleep(30)  # Wait before retrying
    
    async def _poll_device(self, device: Device):
        """Poll a single device and collect metrics"""
        try:
            logger.debug(f"Polling device {device.ip_address}")
            
            # Create polling job record
            polling_job = PollingJob(
                device_id=device.id,
                job_type="metrics",
                status="running",
                started_at=datetime.utcnow()
            )
            self.db_session.add(polling_job)
            self.db_session.commit()
            
            # Collect metrics
            collector = SNMPCollector(device.ip_address, device.snmp_community)
            metrics = await collector.collect_metrics()
            
            # Store metrics in database
            await self._store_metrics(device.id, metrics)
            
            # Publish metrics to RabbitMQ
            await self._publish_metrics(device.id, metrics)
            
            # Update device last_polled timestamp
            device.last_polled = datetime.utcnow()
            device.last_seen = datetime.utcnow()
            self.db_session.commit()
            
            # Update polling job status
            polling_job.status = "completed"
            polling_job.completed_at = datetime.utcnow()
            self.db_session.commit()
            
            logger.debug(f"Successfully polled device {device.ip_address}")
            
        except Exception as e:
            logger.error(f"Failed to poll device {device.ip_address}: {str(e)}")
            
            # Update polling job with error
            if 'polling_job' in locals():
                polling_job.status = "failed"
                polling_job.error_message = str(e)
                polling_job.completed_at = datetime.utcnow()
                self.db_session.commit()
    
    async def _store_metrics(self, device_id: int, metrics: Dict[str, Any]):
        """Store metrics in database"""
        try:
            timestamp = datetime.utcnow()
            
            # Store system metrics
            if metrics.get("system"):
                for metric_name, metric_value in metrics["system"].items():
                    if metric_value is not None:
                        db_metric = DeviceMetric(
                            device_id=device_id,
                            metric_name=f"system.{metric_name}",
                            metric_value=float(metric_value) if isinstance(metric_value, (int, float)) else 0,
                            metric_type="gauge",
                            timestamp=timestamp
                        )
                        self.db_session.add(db_metric)
            
            # Store interface metrics
            if metrics.get("interfaces"):
                for if_name, if_metrics in metrics["interfaces"].items():
                    for metric_name, metric_value in if_metrics.items():
                        if metric_value is not None and metric_name not in ["index"]:
                            db_metric = DeviceMetric(
                                device_id=device_id,
                                metric_name=f"interface.{if_name}.{metric_name}",
                                metric_value=float(metric_value) if isinstance(metric_value, (int, float)) else 0,
                                metric_type="gauge",
                                labels={"interface": if_name},
                                timestamp=timestamp
                            )
                            self.db_session.add(db_metric)
            
            self.db_session.commit()
            
        except Exception as e:
            logger.error(f"Error storing metrics for device {device_id}: {str(e)}")
            self.db_session.rollback()
    
    async def _publish_metrics(self, device_id: int, metrics: Dict[str, Any]):
        """Publish metrics to RabbitMQ"""
        try:
            if self.rabbitmq_client and self.rabbitmq_client.is_connected:
                message = {
                    "device_id": device_id,
                    "timestamp": datetime.utcnow().isoformat(),
                    "metrics": metrics
                }
                
                await self.rabbitmq_client.publish("metrics", message)
                
        except Exception as e:
            logger.error(f"Error publishing metrics to RabbitMQ: {str(e)}")
    
    def get_polling_stats(self) -> Dict[str, Any]:
        """Get polling service statistics"""
        return {
            "is_running": self.is_running,
            "devices_being_polled": len(self.polling_tasks),
            "active_tasks": list(self.polling_tasks.keys())
        }