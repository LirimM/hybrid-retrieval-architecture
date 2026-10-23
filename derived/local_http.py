"""JSON HTTP calls to local services with a Windows socket-exhaustion fallback."""
from __future__ import annotations

import http.client
import io
import json
import secrets
import socket
import urllib.error
import urllib.request
from urllib.parse import urlsplit


def _address_in_use(error: BaseException) -> bool:
    cause = error.reason if isinstance(error, urllib.error.URLError) else error
    return getattr(cause, "winerror", None) == 10048


def enable_local_tcp_fallback() -> None:
    """Opt in during a local run when Windows exhausts dynamic source ports."""
    original = socket.create_connection

    def connect(address, timeout=socket._GLOBAL_DEFAULT_TIMEOUT,
                source_address=None, *, all_errors=False):
        try:
            return original(address, timeout, source_address, all_errors=all_errors)
        except OSError as error:
            if not _address_in_use(error) or address[0] != "127.0.0.1":
                raise
            for _ in range(24):
                source_port = 30000 + secrets.randbelow(15000)
                try:
                    return original(address, timeout, ("127.0.0.2", source_port),
                                    all_errors=all_errors)
                except OSError as retry_error:
                    if not _address_in_use(retry_error):
                        raise
            raise

    socket.create_connection = connect


def _low_port_request(url: str, body: bytes | None, timeout: int) -> dict:
    parsed = urlsplit(url)
    if parsed.scheme != "http" or parsed.hostname != "127.0.0.1" or not parsed.port:
        raise ValueError("Low-port fallback is limited to local HTTP services")
    path = parsed.path or "/"
    if parsed.query:
        path += "?" + parsed.query
    headers = {"Content-Type": "application/json"} if body is not None else {}
    for _ in range(24):
        # A distinct loopback source and port avoid the exhausted dynamic-port pool.
        source_port = 30000 + secrets.randbelow(15000)
        connection = http.client.HTTPConnection(
            "127.0.0.1", parsed.port, timeout=timeout,
            source_address=("127.0.0.2", source_port))
        try:
            connection.request("POST" if body is not None else "GET", path, body, headers)
            response = connection.getresponse()
            payload = response.read()
            if response.status >= 400:
                raise urllib.error.HTTPError(url, response.status, response.reason,
                                             response.headers, io.BytesIO(payload))
            return json.loads(payload)
        except OSError as error:
            if not _address_in_use(error):
                raise
        finally:
            connection.close()
    raise OSError("No local source port available for HTTP fallback")


def json_request(url: str, body: bytes | None = None, timeout: int = 180) -> dict:
    request = urllib.request.Request(
        url, data=body,
        headers={"Content-Type": "application/json"} if body is not None else {})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.load(response)
    except urllib.error.URLError as error:
        if not _address_in_use(error):
            raise
        return _low_port_request(url, body, timeout)
