"""
IP Utils
IP address parsing and CIDR matching.
"""

import ipaddress
from typing import Optional


def get_client_ip(headers: dict, default_ip: str = "unknown") -> str:
    """Extract real client IP from headers."""
    forwarded = headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    
    real_ip = headers.get("x-real-ip", "")
    if real_ip:
        return real_ip
    
    return default_ip


def ip_in_cidr(ip: str, cidr: str) -> bool:
    """Check if IP is in CIDR range."""
    try:
        return ipaddress.ip_address(ip) in ipaddress.ip_network(cidr, strict=False)
    except ValueError:
        return False


def ip_in_list(ip: str, ip_list: list) -> bool:
    """Check if IP matches any entry in list."""
    try:
        client_ip = ipaddress.ip_address(ip)
        for entry in ip_list:
            if "/" in entry:
                if client_ip in ipaddress.ip_network(entry, strict=False):
                    return True
            elif client_ip == ipaddress.ip_address(entry):
                return True
    except ValueError:
        pass
    return False