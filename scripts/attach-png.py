#!/usr/bin/env python3
"""Submit a PNG to OpenClaw from inside the workshop sandbox."""

import argparse
import base64
import json
import os
from pathlib import Path
import uuid


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path)
    parser.add_argument("session")
    parser.add_argument("prompt")
    args = parser.parse_args()

    image = args.image.read_bytes()
    if not image.startswith(b"\x89PNG\r\n\x1a\n") or len(image) > 85_000:
        parser.error("Supply a PNG of at most 85,000 bytes or attach it in the dashboard.")

    params = {
        "agentId": "main",
        "sessionId": args.session,
        "idempotencyKey": str(uuid.uuid4()),
        "deliver": False,
        "message": args.prompt,
        "timeout": 180,
        "attachments": [
            {
                "type": "image",
                "mimeType": "image/png",
                "fileName": args.image.name,
                "content": base64.b64encode(image).decode("ascii"),
            }
        ],
    }
    os.execvp("openclaw", [
        "openclaw", "gateway", "call", "agent", "--expect-final", "--json",
        "--timeout", "190000", "--params", json.dumps(params, separators=(",", ":")),
    ])


if __name__ == "__main__":
    main()
