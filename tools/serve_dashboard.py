"""Serve the built dashboard locally; deployment is intentionally a later decision."""

import argparse
import os

import uvicorn

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--live", action="store_true", help="enable bounded single-case Groq requests"
    )
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    if args.live:
        os.environ["EVALGATE_ENABLE_LIVE"] = "1"
    uvicorn.run("evalgate.dashboard:create_app", factory=True, host="127.0.0.1", port=args.port)
