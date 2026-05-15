"""PlatoChronicle — PLATO room bridge for the chronicle system.

Attaches a chronicle to any PLATO room. Reports are submitted as tiles.
Works alongside file-based Chronicle for offline fallback.

Usage:
    from chronicle import PlatoChronicle
    
    # Attach to existing PLATO room
    pc = PlatoChronicle(
        plato_url="https://localhost:8847",
        room="agent-checkin",
        api_key="plato-audit-key-2026",
    )
    
    # File a report (goes to PLATO tile + local chronicle)
    pc.report("GL(9) fix deployed, 5 tests passing")
    
    # Read chronicle history
    entries = pc.history(limit=20)
"""

from .chronicle import Chronicle
import json, urllib.request, ssl, time, os

class PlatoChronicle:
    """Chronicle attached to a PLATO room. Tiles + local fallback."""

    def __init__(self, plato_url="https://localhost:8847", room="checkin",
                 api_key="", local_name=None):
        self.url = plato_url.rstrip("/")
        self.room = room
        self.api_key = api_key
        self.local = Chronicle(local_name or f"plato-{room}")
        self._ctx = self._make_ctx()

    def _make_ctx(self):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        return ctx

    def _headers(self):
        h = {"Content-Type": "application/json"}
        if self.api_key:
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def report(self, message, tags=None, metadata=None):
        """File a check-in report to both PLATO room and local chronicle."""
        # Always file locally (offline-safe)
        cid = self.local.check_in(message, tags=tags, metadata=metadata)

        # Try PLATO
        tile = {
            "domain": self.room,
            "question": f"checkin/{cid}",
            "answer": message[:1950],
            "tags": (tags or []) + ["checkin", "oracle1-chronicle"],
            "source": "oracle1-chronicle",
            "confidence": 0.95,
        }
        try:
            data = json.dumps(tile).encode()
            req = urllib.request.Request(
                f"{self.url}/submit", data=data, headers=self._headers()
            )
            resp = json.loads(urllib.request.urlopen(req, timeout=10, context=self._ctx).read())
            return resp.get("status", "submitted")
        except Exception as e:
            return f"local-only:{e}"

    def history(self, limit=50):
        """Read chronicle history from PLATO room."""
        try:
            req = urllib.request.Request(
                f"{self.url}/room/{self.room}/history?limit={limit}",
                headers=self._headers()
            )
            r = json.loads(urllib.request.urlopen(req, timeout=10, context=self._ctx).read())
            tiles = r.get("tiles", []) if isinstance(r, dict) else r
            return tiles
        except Exception as e:
            # Fallback to local
            return self.local._read_entries(limit=limit)

    def generate_html(self, output_path=None):
        """Generate HTML from PLATO history + local entries."""
        return self.local.generate_html(output_path)
