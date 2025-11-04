from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import httpx
import logging
from app.config import settings
from app.auth import verify_token, create_token
from app.middleware import AuthMiddleware
from app.utils.http_client import HTTPClient

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="LAN Monitoring API Gateway",
    description="Gateway for LAN Monitoring Microservices",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://frontend:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Auth middleware - exclude auth endpoints
app.add_middleware(AuthMiddleware, exclude_paths=["/health", "/docs", "/redoc", "/openapi.json", "/auth/login"])

# Service URLs
SERVICE_URLS = {
    "auth": settings.AUTH_SERVICE_URL,
    "metrics": settings.METRICS_SERVICE_URL,
    "notifications": settings.NOTIFICATION_SERVICE_URL,
    "storage": settings.STORAGE_SERVICE_URL,
}

http_client = HTTPClient(SERVICE_URLS)

@app.get("/")
async def root():
    return {
        "message": "LAN Monitoring API Gateway",
        "version": "1.0.0",
        "services": list(SERVICE_URLS.keys())
    }

@app.get("/health")
async def health_check():
    """Health check endpoint that verifies all services"""
    services_status = {}
    
    for service_name, service_url in SERVICE_URLS.items():
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{service_url}/health")
                services_status[service_name] = {
                    "status": "healthy" if response.status_code == 200 else "unhealthy",
                    "status_code": response.status_code
                }
        except httpx.ConnectError:
            services_status[service_name] = {
                "status": "unreachable",
                "status_code": 503
            }
        except Exception as e:
            services_status[service_name] = {
                "status": f"error: {str(e)}",
                "status_code": 500
            }
    
    all_healthy = all(
        status["status"] == "healthy" 
        for status in services_status.values()
    )
    
    return {
        "gateway": "healthy",
        "status": "healthy" if all_healthy else "degraded",
        "services": services_status
    }

# Auth endpoints (pass-through to auth service)
@app.post("/auth/login")
async def login(request: Request):
    """Proxy login request to auth service"""
    try:
        body = await request.json()
        response = await http_client.proxy_request("auth", "auth/login", body, method="POST")
        return response
    except Exception as e:
        logger.error(f"Login error: {str(e)}")
        raise HTTPException(status_code=500, detail="Authentication service unavailable")

@app.post("/auth/register")
async def register(request: Request):
    """Proxy register request to auth service"""
    try:
        body = await request.json()
        response = await http_client.proxy_request("auth", "auth/register", body, method="POST")
        return response
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(status_code=500, detail="Authentication service unavailable")

@app.get("/auth/me")
async def get_current_user(current_user: dict = Depends(verify_token)):
    """Get current user info"""
    return current_user

# Proxy routes for different services
@app.api_route("/metrics/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def metrics_proxy(path: str, request: Request, current_user: dict = Depends(verify_token)):
    """Proxy requests to metrics service"""
    try:
        body = await request.body()
        headers = dict(request.headers)
        method = request.method
        
        # Remove gateway-specific headers
        for header in ["host", "content-length"]:
            headers.pop(header, None)
        
        response = await http_client.proxy_request(
            "metrics", 
            f"metrics/{path}", 
            body if body else None,
            headers=headers,
            method=method,
            query_params=dict(request.query_params)
        )
        return response
    except Exception as e:
        logger.error(f"Metrics proxy error: {str(e)}")
        raise HTTPException(status_code=500, detail="Metrics service unavailable")

@app.api_route("/notifications/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def notifications_proxy(path: str, request: Request, current_user: dict = Depends(verify_token)):
    """Proxy requests to notifications service"""
    try:
        body = await request.body()
        headers = dict(request.headers)
        method = request.method
        
        for header in ["host", "content-length"]:
            headers.pop(header, None)
        
        response = await http_client.proxy_request(
            "notifications", 
            f"notifications/{path}", 
            body if body else None,
            headers=headers,
            method=method,
            query_params=dict(request.query_params)
        )
        return response
    except Exception as e:
        logger.error(f"Notifications proxy error: {str(e)}")
        raise HTTPException(status_code=500, detail="Notifications service unavailable")

@app.api_route("/storage/{path:path}", methods=["GET", "POST", "PUT", "DELETE"])
async def storage_proxy(path: str, request: Request, current_user: dict = Depends(verify_token)):
    """Proxy requests to storage service"""
    try:
        body = await request.body()
        headers = dict(request.headers)
        method = request.method
        
        for header in ["host", "content-length"]:
            headers.pop(header, None)
        
        response = await http_client.proxy_request(
            "storage", 
            f"storage/{path}", 
            body if body else None,
            headers=headers,
            method=method,
            query_params=dict(request.query_params)
        )
        return response
    except Exception as e:
        logger.error(f"Storage proxy error: {str(e)}")
        raise HTTPException(status_code=500, detail="Storage service unavailable")

# Error handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {str(exc)}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True if settings.ENVIRONMENT == "development" else False
    )