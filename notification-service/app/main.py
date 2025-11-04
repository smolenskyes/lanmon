from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import asyncio
import logging
from app.database import SessionLocal, engine
from app.models import Base
from app.config import settings
from app.routes import alerts, notifications, rules
from app.consumers.alert_consumer import AlertConsumer
from app.consumers.metrics_consumer import MetricsConsumer
from app.services.rule_engine import RuleEngine

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Notification Service",
    description="Alert and Notification Management Service for LAN Monitoring",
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
app.include_router(alerts.router, prefix="/alerts", tags=["alerts"])
app.include_router(notifications.router, prefix="/notifications", tags=["notifications"])
app.include_router(rules.router, prefix="/rules", tags=["rules"])

# Global services
alert_consumer = None
metrics_consumer = None
rule_engine = None

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
async def root():
    return {"message": "Notification Service for LAN Monitoring System"}

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint"""
    try:
        # Test database connection
        db.execute("SELECT 1")
        
        # Test services status
        alert_consumer_status = "running" if alert_consumer and alert_consumer.is_consuming else "stopped"
        metrics_consumer_status = "running" if metrics_consumer and metrics_consumer.is_consuming else "stopped"
        rule_engine_status = "running" if rule_engine and rule_engine.is_running else "stopped"
        
        return {
            "status": "healthy",
            "service": "notifications",
            "database": "connected",
            "alert_consumer": alert_consumer_status,
            "metrics_consumer": metrics_consumer_status,
            "rule_engine": rule_engine_status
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
    global alert_consumer, metrics_consumer, rule_engine
    
    logger.info("Notification Service starting up...")
    
    try:
        # Initialize rule engine
        rule_engine = RuleEngine()
        await rule_engine.start()
        logger.info("Rule engine started")
        
        # Start alert consumer
        alert_consumer = AlertConsumer(rule_engine)
        asyncio.create_task(alert_consumer.start())
        logger.info("Alert consumer started")
        
        # Start metrics consumer for rule evaluation
        metrics_consumer = MetricsConsumer(rule_engine)
        asyncio.create_task(metrics_consumer.start())
        logger.info("Metrics consumer started")
        
    except Exception as e:
        logger.error(f"Startup failed: {str(e)}")
        raise

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global alert_consumer, metrics_consumer, rule_engine
    
    logger.info("Notification Service shutting down...")
    
    if alert_consumer:
        await alert_consumer.stop()
        logger.info("Alert consumer stopped")
    
    if metrics_consumer:
        await metrics_consumer.stop()
        logger.info("Metrics consumer stopped")
    
    if rule_engine:
        await rule_engine.stop()
        logger.info("Rule engine stopped")

@app.get("/stats")
async def get_notification_stats(db: Session = Depends(get_db)):
    """Get notification service statistics"""
    from app.crud import (
        get_alerts_count,
        get_notifications_count,
        get_rules_count,
        get_active_alerts_count
    )
    
    try:
        stats = {
            "total_alerts": get_alerts_count(db),
            "active_alerts": get_active_alerts_count(db),
            "total_notifications": get_notifications_count(db),
            "total_rules": get_rules_count(db),
            "rule_engine": {
                "active_rules": len(rule_engine.active_rules) if rule_engine else 0,
                "evaluated_metrics": rule_engine.metrics_processed if rule_engine else 0
            }
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Error getting notification stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get notification statistics"
        )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8003,
        reload=True if settings.ENVIRONMENT == "development" else False
    )