from typing import Dict, Any, List
import logging
from .base import BaseCollector
from app.utils.snmp_utils import SNMPClient
from app.utils.oid_library import OIDLibrary

logger = logging.getLogger(__name__)

class SNMPCollector(BaseCollector):
    """SNMP-based metric collector for network devices"""
    
    def __init__(self, device_ip: str, community: str = "public"):
        super().__init__(device_ip, community)
        self.snmp_client = SNMPClient(community)
    
    async def collect_metrics(self) -> Dict[str, Any]:
        """Collect comprehensive metrics from device"""
        try:
            metrics = {
                "device_ip": self.device_ip,
                "timestamp": None,
                "system": {},
                "interfaces": {},
                "network": {},
                "performance": {}
            }
            
            # Collect system metrics
            metrics["system"] = await self._collect_system_metrics()
            
            # Collect interface metrics
            metrics["interfaces"] = await self._collect_interface_metrics()
            
            # Collect network metrics
            metrics["network"] = await self._collect_network_metrics()
            
            # Collect performance metrics
            metrics["performance"] = await self._collect_performance_metrics()
            
            logger.info(f"Successfully collected metrics from {self.device_ip}")
            return metrics
            
        except Exception as e:
            logger.error(f"Error collecting metrics from {self.device_ip}: {str(e)}")
            raise
    
    async def discover_device_info(self) -> Dict[str, Any]:
        """Discover device information"""
        try:
            # Basic system information
            system_oids = [
                OIDLibrary.SYSTEM_DESCRIPTION,
                OIDLibrary.SYSTEM_NAME,
                OIDLibrary.SYSTEM_LOCATION,
                OIDLibrary.SYSTEM_CONTACT,
                OIDLibrary.SYSTEM_UPTIME
            ]
            
            results = await self.snmp_client.snmp_get(self.device_ip, system_oids)
            
            device_info = {
                "ip_address": self.device_ip,
                "sys_descr": results.get(OIDLibrary.SYSTEM_DESCRIPTION, "Unknown"),
                "sys_name": results.get(OIDLibrary.SYSTEM_NAME, "Unknown"),
                "sys_location": results.get(OIDLibrary.SYSTEM_LOCATION, "Unknown"),
                "sys_contact": results.get(OIDLibrary.SYSTEM_CONTACT, "Unknown"),
                "vendor": self._detect_vendor(results.get(OIDLibrary.SYSTEM_DESCRIPTION, "")),
                "device_type": self._detect_device_type(results.get(OIDLibrary.SYSTEM_DESCRIPTION, "")),
                "reachable": True
            }
            
            logger.info(f"Discovered device: {device_info['sys_name']} ({self.device_ip})")
            return device_info
            
        except Exception as e:
            logger.error(f"Error discovering device {self.device_ip}: {str(e)}")
            return {
                "ip_address": self.device_ip,
                "reachable": False,
                "error": str(e)
            }
    
    async def _collect_system_metrics(self) -> Dict[str, Any]:
        """Collect system-level metrics"""
        system_oids = [
            OIDLibrary.SYSTEM_UPTIME,
            OIDLibrary.SYSTEM_SERVICES,
        ]
        
        results = await self.snmp_client.snmp_get(self.device_ip, system_oids)
        
        return {
            "uptime": results.get(OIDLibrary.SYSTEM_UPTIME),
            "services": results.get(OIDLibrary.SYSTEM_SERVICES),
        }
    
    async def _collect_interface_metrics(self) -> Dict[str, Any]:
        """Collect interface statistics"""
        interfaces = {}
        
        try:
            # Get interface indices
            if_indices = await self.snmp_client.snmp_walk(self.device_ip, OIDLibrary.IF_INDEX)
            
            for oid, if_index in if_indices.items():
                if_name_oid = f"{OIDLibrary.IF_DESCR}.{if_index}"
                if_admin_status_oid = f"{OIDLibrary.IF_ADMIN_STATUS}.{if_index}"
                if_oper_status_oid = f"{OIDLibrary.IF_OPER_STATUS}.{if_index}"
                if_speed_oid = f"{OIDLibrary.IF_SPEED}.{if_index}"
                if_in_octets_oid = f"{OIDLibrary.IF_IN_OCTETS}.{if_index}"
                if_out_octets_oid = f"{OIDLibrary.IF_OUT_OCTETS}.{if_index}"
                if_in_errors_oid = f"{OIDLibrary.IF_IN_ERRORS}.{if_index}"
                if_out_errors_oid = f"{OIDLibrary.IF_OUT_ERRORS}.{if_index}"
                
                # Get interface details
                if_details = await self.snmp_client.snmp_get(self.device_ip, [
                    if_name_oid, if_admin_status_oid, if_oper_status_oid,
                    if_speed_oid, if_in_octets_oid, if_out_octets_oid,
                    if_in_errors_oid, if_out_errors_oid
                ])
                
                interface_name = if_details.get(if_name_oid, f"Interface-{if_index}")
                
                interfaces[interface_name] = {
                    "index": if_index,
                    "admin_status": if_details.get(if_admin_status_oid),
                    "oper_status": if_details.get(if_oper_status_oid),
                    "speed": if_details.get(if_speed_oid),
                    "in_octets": if_details.get(if_in_octets_oid),
                    "out_octets": if_details.get(if_out_octets_oid),
                    "in_errors": if_details.get(if_in_errors_oid),
                    "out_errors": if_details.get(if_out_errors_oid),
                }
                
        except Exception as e:
            logger.error(f"Error collecting interface metrics from {self.device_ip}: {str(e)}")
        
        return interfaces
    
    async def _collect_network_metrics(self) -> Dict[str, Any]:
        """Collect network-level metrics (IP, ICMP, TCP, UDP)"""
        network_metrics = {}
        
        try:
            # IP statistics
            ip_oids = [
                OIDLibrary.IP_IN_RECEIVES,
                OIDLibrary.IP_IN_HDR_ERRORS,
                OIDLibrary.IP_IN_DISCARDS,
                OIDLibrary.IP_IN_DELIVERS,
                OIDLibrary.IP_OUT_REQUESTS,
                OIDLibrary.IP_OUT_DISCARDS,
            ]
            
            ip_results = await self.snmp_client.snmp_get(self.device_ip, ip_oids)
            network_metrics["ip"] = ip_results
            
            # ICMP statistics
            icmp_oids = [
                OIDLibrary.ICMP_IN_MSGS,
                OIDLibrary.ICMP_IN_ERRORS,
                OIDLibrary.ICMP_OUT_MSGS,
                OIDLibrary.ICMP_OUT_ERRORS,
            ]
            
            icmp_results = await self.snmp_client.snmp_get(self.device_ip, icmp_oids)
            network_metrics["icmp"] = icmp_results
            
        except Exception as e:
            logger.error(f"Error collecting network metrics from {self.device_ip}: {str(e)}")
        
        return network_metrics
    
    async def _collect_performance_metrics(self) -> Dict[str, Any]:
        """Collect performance metrics (CPU, Memory)"""
        performance_metrics = {}
        
        try:
            # Try to get CPU utilization (vendor-specific)
            cpu_oids = [
                OIDLibrary.CISCO_CPU_1MIN,  # Cisco
                OIDLibrary.CISCO_CPU_5MIN,  # Cisco
            ]
            
            cpu_results = await self.snmp_client.snmp_get(self.device_ip, cpu_oids)
            performance_metrics["cpu"] = cpu_results
            
            # Try to get memory utilization (vendor-specific)
            memory_oids = [
                OIDLibrary.CISCO_MEMORY_POOL_USED,  # Cisco
                OIDLibrary.CISCO_MEMORY_POOL_FREE,  # Cisco
            ]
            
            memory_results = await self.snmp_client.snmp_get(self.device_ip, memory_oids)
            performance_metrics["memory"] = memory_results
            
        except Exception as e:
            logger.error(f"Error collecting performance metrics from {self.device_ip}: {str(e)}")
        
        return performance_metrics
    
    def _detect_vendor(self, sys_descr: str) -> str:
        """Detect device vendor from system description"""
        sys_descr_lower = sys_descr.lower()
        
        if "cisco" in sys_descr_lower:
            return "cisco"
        elif "juniper" in sys_descr_lower:
            return "juniper"
        elif "hp" in sys_descr_lower or "hpe" in sys_descr_lower:
            return "hp"
        elif "huawei" in sys_descr_lower:
            return "huawei"
        elif "extreme" in sys_descr_lower:
            return "extreme"
        else:
            return "generic"
    
    def _detect_device_type(self, sys_descr: str) -> str:
        """Detect device type from system description"""
        sys_descr_lower = sys_descr.lower()
        
        if "router" in sys_descr_lower:
            return "router"
        elif "switch" in sys_descr_lower:
            return "switch"
        elif "firewall" in sys_descr_lower:
            return "firewall"
        elif "server" in sys_descr_lower:
            return "server"
        else:
            return "network_device"