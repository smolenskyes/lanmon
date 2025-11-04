import asyncio
from pysnmp.hlapi import *
import logging
from typing import Dict, List, Any, Optional
from app.config import settings

logger = logging.getLogger(__name__)

class SNMPClient:
    """Async SNMP client for network device communication"""
    
    def __init__(self, community: str = None, timeout: int = None, retries: int = None):
        self.community = community or settings.SNMP_COMMUNITY
        self.timeout = timeout or settings.SNMP_TIMEOUT
        self.retries = retries or settings.SNMP_RETRIES
    
    async def snmp_get(self, device_ip: str, oids: List[str]) -> Dict[str, Any]:
        """Perform SNMP GET operation for multiple OIDs"""
        results = {}
        
        for oid in oids:
            try:
                error_indication, error_status, error_index, var_binds = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: next(
                        getCmd(SnmpEngine(),
                              CommunityData(self.community),
                              UdpTransportTarget((device_ip, 161), timeout=self.timeout, retries=self.retries),
                              ContextData(),
                              *[ObjectType(ObjectIdentity(oid)) for oid in oids])
                    )
                )
                
                if error_indication:
                    logger.error(f"SNMP GET error for {device_ip}: {error_indication}")
                    results[oid] = None
                elif error_status:
                    logger.error(f"SNMP GET error status for {device_ip}: {error_status.prettyPrint()}")
                    results[oid] = None
                else:
                    for var_bind in var_binds:
                        oid_str = str(var_bind[0])
                        value = var_bind[1]
                        results[oid_str] = self._convert_snmp_value(value)
                        
            except Exception as e:
                logger.error(f"SNMP GET exception for {device_ip} OID {oid}: {str(e)}")
                results[oid] = None
        
        return results
    
    async def snmp_walk(self, device_ip: str, oid: str) -> Dict[str, Any]:
        """Perform SNMP WALK operation"""
        results = {}
        
        try:
            for (error_indication, error_status, error_index, var_binds) in await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: list(nextCmd(
                    SnmpEngine(),
                    CommunityData(self.community),
                    UdpTransportTarget((device_ip, 161), timeout=self.timeout, retries=self.retries),
                    ContextData(),
                    ObjectType(ObjectIdentity(oid)),
                    lexicographicMode=False
                ))
            ):
                if error_indication:
                    logger.error(f"SNMP WALK error for {device_ip}: {error_indication}")
                    break
                elif error_status:
                    logger.error(f"SNMP WALK error status for {device_ip}: {error_status.prettyPrint()}")
                    break
                else:
                    for var_bind in var_binds:
                        oid_str = str(var_bind[0])
                        value = var_bind[1]
                        results[oid_str] = self._convert_snmp_value(value)
                        
        except Exception as e:
            logger.error(f"SNMP WALK exception for {device_ip} OID {oid}: {str(e)}")
        
        return results
    
    async def snmp_bulk_walk(self, device_ip: str, oid: str, max_repetitions: int = 50) -> Dict[str, Any]:
        """Perform SNMP BULK WALK operation (more efficient for large tables)"""
        results = {}
        
        try:
            for (error_indication, error_status, error_index, var_binds) in await asyncio.get_event_loop().run_in_executor(
                None,
                lambda: list(bulkCmd(
                    SnmpEngine(),
                    CommunityData(self.community),
                    UdpTransportTarget((device_ip, 161), timeout=self.timeout, retries=self.retries),
                    ContextData(),
                    0, max_repetitions,
                    ObjectType(ObjectIdentity(oid)),
                    lexicographicMode=False
                ))
            ):
                if error_indication:
                    logger.error(f"SNMP BULK WALK error for {device_ip}: {error_indication}")
                    break
                elif error_status:
                    logger.error(f"SNMP BULK WALK error status for {device_ip}: {error_status.prettyPrint()}")
                    break
                else:
                    for var_bind in var_binds:
                        oid_str = str(var_bind[0])
                        value = var_bind[1]
                        results[oid_str] = self._convert_snmp_value(value)
                        
        except Exception as e:
            logger.error(f"SNMP BULK WALK exception for {device_ip} OID {oid}: {str(e)}")
        
        return results
    
    def _convert_snmp_value(self, value) -> Any:
        """Convert SNMP value to Python native type"""
        if hasattr(value, 'prettyPrint'):
            str_value = value.prettyPrint()
            
            # Try to convert to appropriate type
            try:
                if str_value.isdigit():
                    return int(str_value)
                elif str_value.replace('.', '').isdigit():
                    return float(str_value)
                else:
                    return str_value
            except (ValueError, AttributeError):
                return str_value
        else:
            return str(value)
    
    async def check_device_availability(self, device_ip: str) -> bool:
        """Check if device is reachable via SNMP"""
        try:
            results = await self.snmp_get(device_ip, ["1.3.6.1.2.1.1.1.0"])  # sysDescr
            return any(results.values())
        except Exception as e:
            logger.error(f"Device availability check failed for {device_ip}: {str(e)}")
            return False