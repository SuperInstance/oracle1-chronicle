# Oracle1 Chronicle

> A modular drop-in reporting office for any PLATO room or OpenClaw agent.
>
> Every agent needs somewhere to file reports. This is that somewhere.
> Reports accumulate, get summarized after 3 days, and are viewable as
> a dark-themed web chronicle. Works with or without PLATO.

## Quick Start

```bash
# Install
pip install -e .

# Start a chronicle
python3 -m chronicle run                    # 10-minute check-in loop
python3 -m chronicle report "I did X"       # File one report
python3 -m chronicle serve                  # Web server on :4051
python3 -m chronicle gc                     # Run summarization
```

## As a PLATO Room

```python
from chronicle import PlatoChronicle

# Attach to any PLATO room
chronicle = PlatoChronicle(
    plato_url="https://localhost:8847",
    room="agent-name-checkin",
)

# File a report
chronicle.report("Refactored gate pipeline, GL(9) fix ported")

# The chronicle appears in the PLATO room AND as a web page
```

## For OpenClaw Agents

```python
from chronicle import Chronicle

# File-based chronicle (no PLATO needed)
c = Chronicle("my-chronicle")
c.check_in("Daemon running, 5 tasks completed")
c.summarize()  # Compress old entries

# View as HTML
c.generate_html("chronicle.html")
```

## Architecture

Every check-in is a tile/report entry containing:
- **What changed** since last report (git log, task completions)
- **Health status** of tracked processes
- **Blockers** (if any)
- **Timestamp** and check-in number

After 3 days, old entries get summarized into day-groups.
After a week, into week-groups.
Breakthrough/blocker entries persist.

## Web Chronicle

The web view is a single dark-themed HTML page with auto-refresh.
Color-coded borders: blue = routine, red = breakthrough, amber = blocker.

```
http://localhost:4051/checkin-chronicle.html
```
