"""oracle1-chronicle — A modular reporting office for any PLATO room or agent.

Usage:
    from chronicle import Chronicle, PlatoChronicle

    # File-only mode (no PLATO needed)
    c = Chronicle("my-report-log")
    c.check_in("Refactored gate pipeline")

    # PLATO room mode
    pc = PlatoChronicle("https://localhost:8847", "agent-checkin")
    pc.report("GL(9) fix deployed")
"""

from .chronicle import Chronicle
from .plato_bridge import PlatoChronicle

__version__ = "0.1.0"
