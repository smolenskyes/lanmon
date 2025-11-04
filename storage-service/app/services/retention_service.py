import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.config import settings

logger = logging.getLogger(__name__)

class RetentionService:
    """Service for managing data retention policies"""
    
    def __init__(self):
        self.is_running = False
        self.db_session = None
    
    async def start(self):
        """Start retention service"""
        if self.is_running:
            return
        
        self.is_running = True
        self.db_session = next(get_db())
        
        logger.info("Retention service started")
        
        # Start background retention task
        asyncio.create_task(self._retention_loop())
    
    async def stop(self):
        """Stop retention service"""
        self.is_running = False
        if self.db_session:
            self.db_session.close()
        logger.info("Retention service stopped")
    
    async def _retention_loop(self):
        """Main retention loop"""
        while self.is_running:
            try:
                await self._apply_retention_policies()
                await asyncio.sleep(86400)  # Run every 24 hours
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Retention error: {str(e)}")
                await asyncio.sleep(3600)  # Wait 1 hour before retry
    
    async def _apply_retention_policies(self):
        """Apply data retention policies"""
        try:
            # Delete old raw metrics
            await self._delete_old_metrics()
            
            # Delete old device status records
            await self._delete_old_device_status()
            
            # Delete old alert history
            await self._delete_old_alerts()
            
            logger.info("Retention policies applied successfully")
            
        except Exception as e:
            logger.error(f"Error applying retention policies: {str(e)}")
    
    async def _delete_old_metrics(self):
        """Delete metrics older than retention period"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=settings.RETENTION_DAYS_RAW)
            
            # Use TimescaleDB drop_chunks for better performance
            query = text("""
                SELECT drop_chunks(
                    'device_metrics',
                    older_than => :cutoff_date
                )
            """)
            
            result = self.db_session.execute(query, {"cutoff_date": cutoff_date})
            deleted_chunks = result.scalar()
            
            logger.info(f"Deleted {deleted_chunks} chunks of old metrics")
            
        except Exception as e:
            logger.error(f"Error deleting old metrics: {str(e)}")
    
    async def _delete_old_device_status(self):
        """Delete device status records older than retention period"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=settings.RETENTION_DAYS_RAW)
            
            query = text("""
                DELETE FROM device_status 
                WHERE timestamp < :cutoff_date
            """)
            
            result = self.db_session.execute(query, {"cutoff_date": cutoff_date})
            deleted_count = result.rowcount
            
            self.db_session.commit()
            
            logger.info(f"Deleted {deleted_count} old device status records")
            
        except Exception as e:
            logger.error(f"Error deleting old device status: {str(e)}")
            self.db_session.rollback()
    
    async def _delete_old_alerts(self):
        """Delete alert history older than retention period"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=settings.RETENTION_DAYS_AGGREGATED)
            
            query = text("""
                DELETE FROM alert_history 
                WHERE created_at < :cutoff_date
            """)
            
            result = self.db_session.execute(query, {"cutoff_date": cutoff_date})
            deleted_count = result.rowcount
            
            self.db_session.commit()
            
            logger.info(f"Deleted {deleted_count} old alert records")
            
        except Exception as e:
            logger.error(f"Error deleting old alerts: {str(e)}")
            self.db_session.rollback()