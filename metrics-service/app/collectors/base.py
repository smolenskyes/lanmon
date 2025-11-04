from abc import ABC, abstractmethod
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

class BaseCollector(ABC):
    """Base class for all metric collectors"""
    
    def __init__(self, device_ip: str, community: str = "public"):
        self.device_ip = device_ip
        self.community = community
    
    @abstractmethod
    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect metrics from device"""
        pass
    
    @abstractmethod
    async def discover_device_info(self) -> Dict[str, Any]:
        """Discover device information"""
        pass