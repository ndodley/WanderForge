"""
Shared HTTP client for outside services (Open-Meteo now, more in later steps).

It verifies HTTPS certificates with the operating system's trust store (truststore)
instead of Python's built-in list. That way, certificates Windows already trusts, such
as an antivirus or company network that inspects HTTPS, are accepted. Verification
stays ON: invalid or unknown certificates are still rejected.
"""

import ssl

import httpx
import truststore

DEFAULT_TIMEOUT_SECONDS = 10

_ssl_context = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)


def make_client(timeout: float = DEFAULT_TIMEOUT_SECONDS) -> httpx.Client:
    """httpx client with system certificates and a timeout. Use it in a `with` block."""
    return httpx.Client(timeout=timeout, verify=_ssl_context)
