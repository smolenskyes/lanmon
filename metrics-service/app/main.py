from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
import asyncio
import logging
from app.database import SessionLocal, engine
from app.models import Base
from app.config import settings
from app.routes import devices, metrics
from app.services.polling_service import PollingService
from app.utils.oid_library import OIDLibrary

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Metrics Service",
    description="Network Device Metrics Collection Service for LAN Monitoring",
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
app.include_router(devices.router, prefix="/devices", tags=["devices"])
app.include_router(metrics.router, prefix="/metrics", tags=["metrics"])

# Global polling service instance
polling_service = None

# Dependency to get database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
async def root():
    return {"message": "Metrics Service for LAN Monitoring System"}

@app.get("/health")
async def health_check(db: Session = Depends(get_db)):
    """Health check endpoint"""
    try:
        # Test database connection
        db.execute("SELECT 1")
        
        # Test polling service status
        polling_status = "running" if polling_service and polling_service.is_running else "stopped"
        
        return {
            "status": "healthy",
            "service": "metrics",
            "database": "connected",
            "polling_service": polling_status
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
    global polling_service
    
    logger.info("Metrics Service starting up...")
    
    # Initialize OID library
    OIDLibrary.initialize()
    logger.info("OID Library initialized")
    
    # Start polling service
    polling_service = PollingService()
    asyncio.create_task(polling_service.start())
    logger.info("Polling service started")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global polling_service
    
    logger.info("Metrics Service shutting down...")
    
    if polling_service:
        await polling_service.stop()
        logger.info("Polling service stopped")

@app.post("/polling/start")
async def start_polling():
    """Start the polling service"""
    global polling_service
    
    if not polling_service:
        polling_service = PollingService()
    
    if not polling_service.is_running:
        asyncio.create_task(polling_service.start())
        return {"message": "Polling service started"}
    else:
        return {"message": "Polling service is already running"}

@app.post("/polling/stop")
async def stop_polling():
    """Stop the polling service"""
    global polling_service
    
    if polling_service and polling_service.is_running:
        await polling_service.stop()
        return {"message": "Polling service stopped"}
    else:
        return {"message": "Polling service is not running"}

@app.get("/polling/status")
async def get_polling_status():
    """Get polling service status"""
    global polling_service
    
    if polling_service:
        return {
            "is_running": polling_service.is_running,
            "devices_being_polled": polling_service.get_polling_stats()
        }
    else:
        return {"is_running": False, "devices_being_polled": 0}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8002,
        reload=True if settings.ENVIRONMENT == "development" else False
    )