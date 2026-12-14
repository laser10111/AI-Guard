"""F05 delivery. Each source has independent retry and work budgets."""
import asyncio
import hashlib
import sqlite3
import ssl

import httpx

from telemetry import AUTH, PROXY, canonical, decode_batch

ENDPOINT = "https://127.0.0.1:9443/v1/events"
TRANSIENT = {408, 429, 500, 502, 503, 504}


class DeliveryError(Exception):
    """Closed diagnostic codes only. No headers, payload or exception text."""


def https_client(cert):
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.minimum_version = ssl.TLSVersion.TLSv1_2
    context.load_verify_locations(cafile=str(cert))
    return httpx.AsyncClient(verify=context, trust_env=False, follow_redirects=False, timeout=5)


async def send(client, events, source, token):
    body = canonical(events).encode()
    decode_batch(body, source)
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    for attempt in range(3):
        delay = .2 * 2**attempt
        try:
            async with asyncio.timeout(8):
                async with client.stream("POST", ENDPOINT, content=body, headers=headers,
                                         follow_redirects=False) as response:
                    code = response.status_code
                    if code == 204:
                        if response.headers.get_list("x-batch-sha256") != [
                                hashlib.sha256(body).hexdigest()]:
                            raise DeliveryError("invalid_ack")
                        return code
                    if code in (409, 422):
                        return code
                    error = f"http_{code}"
                    if code not in TRANSIENT:
                        raise DeliveryError(error)
                    retry = response.headers.get("retry-after")
                    if retry:
                        if len(retry) > 2 or not retry.isdigit() or int(retry) > 2:
                            raise DeliveryError(error + "_deferred")
                        delay = max(delay, int(retry))
        except (TimeoutError, httpx.TimeoutException):
            error = "timeout"
        except httpx.TransportError as exc:
            if isinstance(exc.__cause__, ssl.SSLError) or "CERTIFICATE_VERIFY_FAILED" in str(exc):
                raise DeliveryError("tls_verification") from None
            error = "transport"
        if attempt < 2:
            await asyncio.sleep(delay)
    raise DeliveryError(error)


async def drain(client, queue, source, token, batches, report):
    # A bad batch is divided until the collector rejects a single event.
    budget = 40
    for _ in range(batches):
        events = await asyncio.to_thread(queue.events, isolate=True)
        if not events:
            if await asyncio.to_thread(queue.pending_count):
                continue
            break
        pending = [events]
        while pending:
            if budget == 0:
                raise DeliveryError("split_budget")
            budget -= 1
            batch = pending.pop()
            code = await send(client, batch, source, token)
            if code == 204:
                await asyncio.to_thread(queue.acknowledge, batch)
                report["confirmed"] += len(batch)
            elif len(batch) == 1:
                await asyncio.to_thread(queue.acknowledge, batch, f"http_{code}")
            else:
                middle = len(batch)//2
                pending.extend([batch[middle:], batch[:middle]])


async def flush(client, store, proxy, tokens, *, batches=10, diagnostics=None):
    if type(batches) is not int or not 1 <= batches <= 10:
        raise ValueError("Invalid export budget")
    counts = {}
    for source, queue in ((AUTH, store), (PROXY, proxy)):
        report = {"confirmed": 0}
        try:
            await drain(client, queue, source, tokens[source], batches, report)
            report["pending"] = await asyncio.to_thread(queue.pending_count)
            report["quarantined"] = await asyncio.to_thread(queue.dead_count)
        except DeliveryError as exc:
            report["error"] = str(exc)
        except (ValueError, sqlite3.Error, RecursionError, OverflowError, OSError):
            report["error"] = "local_storage_or_contract"
        if "error" in report:
            try:
                await asyncio.to_thread(queue.record_error, report["error"])
            except (sqlite3.Error, OSError):
                report["counter_unavailable"] = True
        counts[source] = None if "error" in report else report["confirmed"]
        if diagnostics is not None:
            diagnostics[source] = report
    return counts
