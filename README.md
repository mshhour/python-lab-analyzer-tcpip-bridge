# Python Lab Analyzer TCP/IP Bridge (ASTM / HL7 Starter)

Lightweight, zero-dependency Python `asyncio` TCP/IP middleware for medical laboratory analyzers (e.g., CBC, chemistry, and blood gas analyzers) supporting ASTM E1381/E1394 framing and ERP webhook forwarding (such as Odoo REST endpoints).

## Key Features

- **ASTM Protocol Framing & Handshake:** Handles `ENQ`, `STX ... ETX/ETB + Checksum + CR/LF`, `EOT`, and replies with deterministic `ACK` / `NAK` control bytes.
- **Structured Result Parsing:** Extracts Patient (`P`), Order (`O`), and Result (`R`) records into clean JSON payloads.
- **Resilient ERP Dispatch:** Retries transient HTTP failures with exponential backoff while keeping analyzer TCP sessions non-blocking.
- **Containerized Ready:** Includes `Dockerfile` and GitHub Actions CI unit tests.

## Quick Start

```bash
python3 -m unittest discover -s tests -v
ERP_WEBHOOK_URL="https://erp.example.com/api/lab/results" \
ERP_API_TOKEN="CHANGE_ME" \
python3 -m bridge.server --host 0.0.0.0 --port 5500
```

## License

MIT
