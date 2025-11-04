from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import asyncio
import logging
from app.database import SessionLocal, engine
from app.models import Base
from app.config import settings
from app.routes import metrics, devices, analytics
from app.consumers.metrics_consumer import MetricsConsumer
from app.services.retention_service import RetentionService

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Storage Service",
    description="Time-series Data Storage and Analytics Service for LAN Monitoring",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000", "http://api-gateway:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(metrics.router, prefix="/metrics", tags=["metrics"])
app.include_router(devices.router, prefix="/devices", tags=["devices"])
app.include_router(analytics.router, prefix="/analytics", tags=["analytics"])

# Global services
metrics_consumer = None
retention_service = None

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
async def root():
    return {"message": "Storage Service for LAN Monitoring System"}

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint"""
    try:
        # Test database connection
        db.execute("SELECT 1")
        
        # Test services status
        consumer_status = "running" if metrics_consumer and metrics_consumer.is_consuming else "stopped"
        retention_status = "running" if retention_service and retention_service.is_running else "stopped"
        
        return {
            "status": "healthy",
            "service": "storage",
            "database": "connected",
            "metrics_consumer": consumer_status,
            "retention_service": retention_status
        }
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Service health check failed"
        )

@app.on_event("startup")
async def startup_event():
    """Initialize service on startup"""
    global metrics_consumer, retention_service
    
    logger.info("Storage Service starting up...")
    
    try:
        # Start metrics consumer
        metrics_consumer = MetricsConsumer()
        asyncio.create_task(metrics_consumer.start())
        logger.info("Metrics consumer started")
        
        # Start retention service
        retention_service = RetentionService()
        asyncio.create_task(retention_service.start())
        logger.info("Retention service started")
        
    except Exception as e:
        logger.error(f"Startup failed: {str(e)}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global metrics_consumer, retention_service
    
    logger.info("Storage Service shutting down...")
    
    if metrics_consumer:
        await metrics_consumer.stop()
        logger.info("Metrics consumer stopped")
    
    if retention_service:
        await retention_service.stop()
        logger.info("Retention service stopped")

@app.get("/storage/stats")
async def get_storage_stats(db: Session = Depends(get_db)):
    """Get storage statistics"""
    from app.services.metrics_service import MetricsService
    from app.crud import get_devices_count, get_metrics_count
    
    try:
        metrics_service = MetricsService(db)
        
        stats = {
            "total_devices": get_devices_count(db),
            "total_metrics": get_metrics_count(db),
            "metrics_last_24h": metrics_service.get_metrics_count_since(hours=24),
            "database_size": "N/A",  # Could be implemented with specific queries
            "retention_policies": {
                "raw_data_days": 30,
                "aggregated_data_months": 12
            }
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting storage stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get storage statistics"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8004,
        reload=True if settings.ENVIRONMENT == "development" else False
    )