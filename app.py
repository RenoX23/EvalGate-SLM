"""Public Vercel entry point: recorded evidence only, never paid inference."""

import os
from pathlib import Path

from evalgate.dashboard import create_app

hosts = {"localhost", "127.0.0.1", "evalgate-slm.vercel.app"}
for name in ("VERCEL_URL", "VERCEL_PROJECT_PRODUCTION_URL"):
    if value := os.environ.get(name):
        hosts.add(value)

app = create_app(
    root=Path(__file__).resolve().parent, public_demo=True, allowed_hosts=sorted(hosts)
)
