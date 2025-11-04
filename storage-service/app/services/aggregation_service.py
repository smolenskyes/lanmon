import asyncio
import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db

logger = logging.getLogger(__name__)

class AggregationService:
    """Service for creating aggregated metrics"""
    
    def __init__(self):
        self.is_running = False
        self.db_session = None
    
    async def start(self):
        """Start aggregation service"""
        if self.is_running:
            return
        
        self.is_running = True
        self.db_session = next(get_db())
        
        logger.info("Aggregation service started")
        
        # Start background aggregation task
        asyncio.create_task(self._aggregation_loop())
    
    async def stop(self):
        """Stop aggregation service"""
        self.is_running = False
        if self.db_session:
            self.db_session.close()
        logger.info("Aggregation service stopped")
    
    async def _aggregation_loop(self):
        """Main aggregation loop"""
        while self.is_running:
            try:
                await self._run_aggregations()
                await asyncio.sleep(3600)  # Run every hour
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Aggregation error: {str(e)}")
                await asyncio.sleep(300)  # Wait 5 minutes before retry
    
    async def _run_aggregations(self):
        """Run all aggregation tasks"""
        try:
            # Refresh continuous aggregates
            await self._refresh_continuous_aggregates()
            
            # Create daily aggregates
            await self._create_daily_aggregates()
            
            logger.debug("Aggregations completed successfully")
            
        except Exception as e:
            logger.error(f"Error running aggregations: {str(e)}")
    
    async def _refresh_continuous_aggregates(self):
        """Refresh TimescaleDB continuous aggregates"""
        try:
            aggregates = ["metrics_1h", "metrics_1d"]
            
            for aggregate in aggregates:
                query = f"CALL refresh_continuous_aggregate('{aggregate}', NULL, NULL);"
                self.db_session.execute(text(query))
            
            self.db_session.commit()
            logger.debug("Continuous aggregates refreshed")
            
        except Exception as e:
            logger.error(f"Error refreshing continuous aggregates: {str(e)}")
            self.db_session.rollback()
    
    async def _create_daily_aggregates(self):
        """Create daily aggregated metrics for reporting"""
        try:
            # Aggregate for previous day
            end_date = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
            start_date = end_date - timedelta(days=1)
            
            query = """
            INSERT INTO aggregated_metrics 
            (device_id, metric_name, avg_value, min_value, max_value, count, time_bucket, aggregation_interval)
            SELECT 
                device_id,
                metric_name,
                AVG(metric_value) as avg_value,
                MIN(metric_value) as min_value,
                MAX(metric_value) as max_value,
                COUNT(*) as count,
                DATE_TRUNC('day', timestamp) as time_bucket,
                '1d' as aggregation_interval
            FROM device_metrics
            WHERE timestamp >= :start_date AND timestamp < :end_date
            GROUP BY device_id, metric_name, DATE_TRUNC('day', timestamp)
            ON CONFLICT (device_id, metric_name, time_bucket, aggregation_interval) 
            DO UPDATE SET
                avg_value = EXCLUDED.avg_value,
                min_value = EXCLUDED.min_value,
                max_value = EXCLUDED.max_value,
                count = EXCLUDED.count
            """
            
            self.db_session.execute(
                text(query),
                {"start_date": start_date, "end_date": end_date}
            )
            self.db_session.commit()
            
            logger.debug("Daily aggregates created")
            
        except Exception as e:
            logger.error(f"Error creating daily aggregates: {str(e)}")
            self.db_session.rollback()