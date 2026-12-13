"""Bounded outbox delivery with explicit acknowledgement of the exact request."""
import asyncio
import hashlib
import sqlite3
import ssl

import httpx

from telemetry import AUTH, PROXY, canonical, decode_batch

ENDPOINT = "https://127.0.0.1:9443/v1/events"


def https_client(cert):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.load_verify_locations(cafile=str(cert))
    return httpx.AsyncClient(verify=context, trust_env=False, follow_redirects=False, timeout=5)


async def deliver(client, queue, source, token):
    events = await asyncio.to_thread(queue.events)
    if not events:
        return 0
    body = canonical(events).encode()
    decode_batch(body, source)
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    async with asyncio.timeout(8):
        async with client.stream("POST", ENDPOINT, content=body, headers=headers,
                                 follow_redirects=False) as response:
            if (response.status_code != 204 or response.headers.get_list("x-batch-sha256")
                    != [hashlib.sha256(body).hexdigest()]):
                raise ValueError("Unconfirmed batch")
    await asyncio.to_thread(queue.acknowledge, events)
    return len(events)


async def flush(client, store, proxy, tokens):
    """Retry temporary transport failures once. Keep the two sources independent."""
    counts = {}
    for source, queue in ((AUTH, store), (PROXY, proxy)):
        counts[source] = None
        for attempt in range(2):
            try:
                counts[source] = await deliver(client, queue, source, tokens[source])
                break
            except (TimeoutError, httpx.TransportError):
                if not attempt:
                    await asyncio.sleep(.2)
            except (ValueError, sqlite3.Error, RecursionError, OverflowError):
                break
    return counts
