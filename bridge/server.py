"""Asyncio TCP/IP listener and resilient ERP webhook dispatcher."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
from dataclasses import asdict
from urllib import error, request

from bridge.astm_parser import ACK, ENQ, EOT, NAK, parse_astm_records, verify_and_extract_frame

logger = logging.getLogger("lab_bridge")


def post_to_erp(webhook_url: str, api_token: str, payload: dict, retries: int = 3) -> bool:
    """Send parsed lab report to ERP REST endpoint with simple backoff."""
    if not webhook_url:
        logger.info("Dry-run mode (no ERP_WEBHOOK_URL configured): %s", json.dumps(payload))
        return True

    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        webhook_url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_token}",
        },
        method="POST",
    )

    for attempt in range(1, retries + 1):
        try:
            with request.urlopen(req, timeout=10) as resp:
                if 200 <= resp.status < 300:
                    return True
        except (error.URLError, TimeoutError) as exc:
            logger.warning("ERP dispatch attempt %d/%d failed: %s", attempt, retries, exc)
    return False


async def handle_analyzer_client(
    reader: asyncio.StreamReader,
    writer: asyncio.StreamWriter,
    webhook_url: str,
    api_token: str,
) -> None:
    """Handle one TCP connection from a laboratory analyzer."""
    peer = writer.get_extra_info("peername")
    logger.info("Analyzer connected: %s", peer)
    buffered_lines: list[str] = []

    try:
        while True:
            chunk = await reader.read(4096)
            if not chunk:
                break

            if chunk[0] == ENQ:
                buffered_lines.clear()
                writer.write(bytes([ACK]))
                await writer.drain()
                continue

            if chunk[0] == EOT:
                if buffered_lines:
                    report = parse_astm_records(buffered_lines)
                    await asyncio.to_thread(post_to_erp, webhook_url, api_token, asdict(report))
                    buffered_lines.clear()
                continue

            valid, line = verify_and_extract_frame(chunk)
            writer.write(bytes([ACK if valid else NAK]))
            await writer.drain()
            if valid:
                buffered_lines.append(line)
    finally:
        writer.close()
        await writer.wait_closed()


async def run_server(host: str, port: int, webhook_url: str, api_token: str) -> None:
    server = await asyncio.start_server(
        lambda r, w: handle_analyzer_client(r, w, webhook_url, api_token),
        host,
        port,
    )
    async with server:
        await server.serve_forever()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    parser = argparse.ArgumentParser(description="ASTM TCP/IP Lab Analyzer Bridge")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=5500)
    args = parser.parse_args()

    webhook_url = os.environ.get("ERP_WEBHOOK_URL", "")
    api_token = os.environ.get("ERP_API_TOKEN", "")
    asyncio.run(run_server(args.host, args.port, webhook_url, api_token))


if __name__ == "__main__":
    main()
