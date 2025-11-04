import asyncio
import ipaddress
from typing import List, Dict, Any
import logging
from app.utils.snmp_utils import SNMPClient

logger = logging.getLogger(__name__)

class DeviceDiscovery:
    """Network device discovery service"""
    
    def __init__(self, community: str = "public"):
        self.snmp_client = SNMPClient(community)
        self.discovered_devices = []
    
    async def discover_network(self, network_range: str) -> List[Dict[str, Any]]:
        """Discover devices in a network range"""
        try:
            network = ipaddress.ip_network(network_range, strict=False)
            tasks = []
            
            # Limit to reasonable number of hosts for demo
            hosts = list(network.hosts())[:254]  # First 254 hosts
            
            logger.info(f"Starting discovery for {network_range} ({len(hosts)} hosts)")
            
            # Create tasks for each host
            for host in hosts:
                task = self._check_host(str(host))
                tasks.append(task)
            
            # Wait for all checks to complete
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter successful discoveries
            discovered = [result for result in results if isinstance(result, dict) and result.get("reachable")]
            
            logger.info(f"Discovery completed: {len(discovered)} devices found")
            return discovered
            
        except Exception as e:
            logger.error(f"Network discovery failed for {network_range}: {str(e)}")
            return []
    
    async def _check_host(self, host_ip: str) -> Dict[str, Any]:
        """Check if a host is reachable and get basic info"""
        try:
            # Check SNMP availability
            is_reachable = await self.snmp_client.check_device_availability(host_ip)
            
            if is_reachable:
                # Get basic system info
                collector = SNMPCollector(host_ip)
                device_info = await collector.discover_device_info()
                return device_info
            else:
                return {
                    "ip_address": host_ip,
                    "reachable": False
                }
                
        except Exception as e:
            logger.debug(f"Host {host_ip} is not reachable: {str(e)}")
            return {
                "ip_address": host_ip,
                "reachable": False,
                "error": str(e)
            }