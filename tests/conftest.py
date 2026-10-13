import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# backend/ modules use flat imports (from utils.geo import ...); the MCP
# server is a plain directory — put both on sys.path like their runtimes do.
for p in (ROOT / "backend", ROOT / "mcp_server"):
    sys.path.insert(0, str(p))
