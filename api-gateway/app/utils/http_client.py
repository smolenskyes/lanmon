import httpx
import logging
from typing import Dict, Any, Optional
from fastapi import HTTPException

logger = logging.getLogger(__name__)

class HTTPClient:
    def __init__(self, service_urls: Dict[str, str], timeout: float = 30.0):
        self.service_urls = service_urls
        self.timeout = timeout
        
    async def proxy_request(
        self, 
        service_name: str, 
        path: str, 
        body: Optional[Any] = None,
        headers: Optional[Dict[str, str]] = None,
        method: str = "GET",
        query_params: Optional[Dict[str, Any]] = None
    ) -> Any:
        """
        Proxy request to target service
        """
        if service_name not in self.service_urls:
            raise HTTPException(status_code=500, detail=f"Unknown service: {service_name}")
            
        service_url = self.service_urls[service_name]
        target_url = f"{service_url}/{path}"
        
        # Prepare headers
        request_headers = headers.copy() if headers else {}
        
        # Remove gateway-specific headers that might cause issues
        request_headers.pop("host", None)
        request_headers.pop("content-length", None)
        
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                # Make request to target service
                response = await client.request(
                    method=method,
                    url=target_url,
                    content=body,
                    headers=request_headers,
                    params=query_params
                )
                
                # Return response from target service
                if response.status_code >= 400:
                    logger.error(
                        f"Service {service_name} returned error: "
                        f"{response.status_code} - {response.text}"
                    )
                    
                # Return the response from the target service
                return httpx.Response(
                    status_code=response.status_code,
                    content=response.content,
                    headers=dict(response.headers)
                )
                
        except httpx.ConnectError:
            logger.error(f"Cannot connect to service: {service_name} at {target_url}")
            raise HTTPException(
                status_code=503, 
                detail=f"Service {service_name} is unavailable"
            )
        except httpx.TimeoutException:
            logger.error(f"Request timeout to service: {service_name}")
            raise HTTPException(
                status_code=504, 
                detail=f"Service {service_name} timeout"
            )
        except Exception as e:
            logger.error(f"Unexpected error proxying to {service_name}: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail=f"Internal gateway error"
            )
    
    async def health_check(self, service_name: str) -> Dict[str, Any]:
        """
        Check health of a specific service
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.service_urls[service_name]}/health")
                return {
                    "status": "healthy" if response.status_code == 200 else "unhealthy",
                    "status_code": response.status_code,
                    "response": response.json() if response.status_code == 200 else None
                }
        except Exception as e:
            return {
                "status": "unreachable",
                "error": str(e)
            }