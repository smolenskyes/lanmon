class OIDLibrary:
    """SNMP OID library for common network device metrics"""
    
    # System OIDs
    SYSTEM_DESCRIPTION = "1.3.6.1.2.1.1.1.0"
    SYSTEM_UPTIME = "1.3.6.1.2.1.1.3.0"
    SYSTEM_CONTACT = "1.3.6.1.2.1.1.4.0"
    SYSTEM_NAME = "1.3.6.1.2.1.1.5.0"
    SYSTEM_LOCATION = "1.3.6.1.2.1.1.6.0"
    SYSTEM_SERVICES = "1.3.6.1.2.1.1.7.0"
    
    # Interface OIDs
    IF_NUMBER = "1.3.6.1.2.1.2.1.0"
    IF_INDEX = "1.3.6.1.2.1.2.2.1.1"
    IF_DESCR = "1.3.6.1.2.1.2.2.1.2"
    IF_TYPE = "1.3.6.1.2.1.2.2.1.3"
    IF_MTU = "1.3.6.1.2.1.2.2.1.4"
    IF_SPEED = "1.3.6.1.2.1.2.2.1.5"
    IF_PHYS_ADDRESS = "1.3.6.1.2.1.2.2.1.6"
    IF_ADMIN_STATUS = "1.3.6.1.2.1.2.2.1.7"
    IF_OPER_STATUS = "1.3.6.1.2.1.2.2.1.8"
    IF_LAST_CHANGE = "1.3.6.1.2.1.2.2.1.9"
    IF_IN_OCTETS = "1.3.6.1.2.1.2.2.1.10"
    IF_IN_UCAST_PKTS = "1.3.6.1.2.1.2.2.1.11"
    IF_IN_NUCAST_PKTS = "1.3.6.1.2.1.2.2.1.12"
    IF_IN_DISCARDS = "1.3.6.1.2.1.2.2.1.13"
    IF_IN_ERRORS = "1.3.6.1.2.1.2.2.1.14"
    IF_IN_UNKNOWN_PROTOS = "1.3.6.1.2.1.2.2.1.15"
    IF_OUT_OCTETS = "1.3.6.1.2.1.2.2.1.16"
    IF_OUT_UCAST_PKTS = "1.3.6.1.2.1.2.2.1.17"
    IF_OUT_NUCAST_PKTS = "1.3.6.1.2.1.2.2.1.18"
    IF_OUT_DISCARDS = "1.3.6.1.2.1.2.2.1.19"
    IF_OUT_ERRORS = "1.3.6.1.2.1.2.2.1.20"
    IF_OUT_QLEN = "1.3.6.1.2.1.2.2.1.21"
    
    # IP OIDs
    IP_FORWARDING = "1.3.6.1.2.1.4.1.0"
    IP_DEFAULT_TTL = "1.3.6.1.2.1.4.2.0"
    IP_IN_RECEIVES = "1.3.6.1.2.1.4.3.0"
    IP_IN_HDR_ERRORS = "1.3.6.1.2.1.4.4.0"
    IP_IN_ADDR_ERRORS = "1.3.6.1.2.1.4.5.0"
    IP_FORW_DATAGRAMS = "1.3.6.1.2.1.4.6.0"
    IP_IN_UNKNOWN_PROTOS = "1.3.6.1.2.1.4.7.0"
    IP_IN_DISCARDS = "1.3.6.1.2.1.4.8.0"
    IP_IN_DELIVERS = "1.3.6.1.2.1.4.9.0"
    IP_OUT_REQUESTS = "1.3.6.1.2.1.4.10.0"
    IP_OUT_DISCARDS = "1.3.6.1.2.1.4.11.0"
    IP_OUT_NO_ROUTES = "1.3.6.1.2.1.4.12.0"
    IP_REASM_TIMEOUT = "1.3.6.1.2.1.4.13.0"
    IP_REASM_REQDS = "1.3.6.1.2.1.4.14.0"
    IP_REASM_OKS = "1.3.6.1.2.1.4.15.0"
    IP_REASM_FAILS = "1.3.6.1.2.1.4.16.0"
    IP_FRAG_OKS = "1.3.6.1.2.1.4.17.0"
    IP_FRAG_FAILS = "1.3.6.1.2.1.4.18.0"
    IP_FRAG_CREATES = "1.3.6.1.2.1.4.19.0"
    
    # ICMP OIDs
    ICMP_IN_MSGS = "1.3.6.1.2.1.5.1.0"
    ICMP_IN_ERRORS = "1.3.6.1.2.1.5.2.0"
    ICMP_OUT_MSGS = "1.3.6.1.2.1.5.14.0"
    ICMP_OUT_ERRORS = "1.3.6.1.2.1.5.15.0"
    
    # TCP OIDs
    TCP_ACTIVE_OPENS = "1.3.6.1.2.1.6.5.0"
    TCP_PASSIVE_OPENS = "1.3.6.1.2.1.6.6.0"
    TCP_ATTEMPT_FAILS = "1.3.6.1.2.1.6.7.0"
    TCP_ESTAB_RESETS = "1.3.6.1.2.1.6.8.0"
    TCP_CURR_ESTAB = "1.3.6.1.2.1.6.9.0"
    TCP_IN_SEGS = "1.3.6.1.2.1.6.10.0"
    TCP_OUT_SEGS = "1.3.6.1.2.1.6.11.0"
    TCP_RETRAN_SEGS = "1.3.6.1.2.1.6.12.0"
    
    # UDP OIDs
    UDP_IN_DATAGRAMS = "1.3.6.1.2.1.7.1.0"
    UDP_NO_PORTS = "1.3.6.1.2.1.7.2.0"
    UDP_IN_ERRORS = "1.3.6.1.2.1.7.3.0"
    UDP_OUT_DATAGRAMS = "1.3.6.1.2.1.7.4.0"
    
    # Cisco-specific OIDs
    CISCO_MEMORY_POOL_USED = "1.3.6.1.4.1.9.9.48.1.1.1.5.1"
    CISCO_MEMORY_POOL_FREE = "1.3.6.1.4.1.9.9.48.1.1.1.6.1"
    CISCO_CPU_1MIN = "1.3.6.1.4.1.9.9.109.1.1.1.1.6.1"
    CISCO_CPU_5MIN = "1.3.6.1.4.1.9.9.109.1.1.1.1.7.1"
    
    # Vendor mappings
    VENDOR_OIDS = {
        "1.3.6.1.4.1.9": "cisco",
        "1.3.6.1.4.1.2636": "juniper",
        "1.3.6.1.4.1.11": "hp",
        "1.3.6.1.4.1.2011": "huawei",
        "1.3.6.1.4.1.4526": "extreme",
    }
    
    @classmethod
    def initialize(cls):
        """Initialize the OID library - placeholder for future enhancements"""
        pass
    
    @classmethod
    def get_vendor_from_oid(cls, oid: str) -> str:
        """Get vendor name from OID"""
        for vendor_oid, vendor_name in cls.VENDOR_OIDS.items():
            if oid.startswith(vendor_oid):
                return vendor_name
        return "unknown"