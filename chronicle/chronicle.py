"""Core Chronicle — file-based reporting office for any agent.

Keeps a running log of check-ins, summarizes old entries,
and generates a browsable HTML chronicle. No PLATO dependency.

Usage:
    from chronicle import Chronicle
    c = Chronicle("my-chronicle")
    c.check_in("Task completed", status="ok")
"""

import json, time, os, textwrap
from datetime import datetime, timedelta
from collections import defaultdict

class Chronicle:
    """A persistent, auto-summarizing check-in log for any agent."""

    def __init__(self, name, data_dir="/tmp/chronicles"):
        self.name = name
        self.dir = os.path.join(data_dir, name)
        self.entries_file = os.path.join(self.dir, "entries.jsonl")
        self.summary_file = os.path.join(self.dir, "summaries.jsonl")
        self.state_file = os.path.join(self.dir, "state.json")
        self.html_file = os.path.join(self.dir, f"{name}.html")
        self.count = 0
        os.makedirs(self.dir, exist_ok=True)
        self._load_state()

    def _load_state(self):
        try:
            with open(self.state_file) as f:
                s = json.load(f)
                self.count = s.get("count", 0)
        except:
            self.count = 0

    def _save_state(self):
        with open(self.state_file, "w") as f:
            json.dump({"count": self.count, "updated": time.time()}, f)

    def _read_entries(self, limit=500):
        entries = []
        try:
            with open(self.entries_file) as f:
                for line in f:
                    if line.strip():
                        entries.append(json.loads(line))
        except:
            pass
        return entries[-limit:]

    def check_in(self, report, status="ok", tags=None, metadata=None):
        """File a check-in report. Returns entry ID."""
        self.count += 1
        now = time.time()
        entry = {
            "id": f"ci-{self.count}",
            "checkin": self.count,
            "time": now,
            "date": datetime.utcfromtimestamp(now).strftime("%Y-%m-%d %H:%M"),
            "report": report[:2000],
            "status": status,
            "tags": tags or [],
            "metadata": metadata or {},
        }
        with open(self.entries_file, "a") as f:
            f.write(json.dumps(entry) + "\n")
        self._save_state()
        return entry["id"]

    def summarize(self, max_entries=200):
        """Summarize old entries. Keeps recent, groups old by day.
        
        max_entries: target total entries after summarization (~1 page = ~30 entries)
        """
        entries = self._read_entries(limit=1000)
        if len(entries) <= max_entries:
            return 0  # Under threshold

        now = time.time()
        recent = []      # < 3 days: keep as-is
        day_groups = defaultdict(list)   # 3-7 days: per day
        week_groups = defaultdict(list)  # > 7 days: per week
        important = []   # keep regardless

        for e in entries:
            age_days = (now - e["time"]) / 86400
            tags = " ".join(e.get("tags", []))
            is_important = any(kw in tags.lower() for kw in ["breakthrough", "blocker", "milestone", "finding"])

            if is_important:
                important.append(e)
            elif age_days < 3:
                recent.append(e)
            elif age_days < 7:
                day = datetime.utcfromtimestamp(e["time"]).strftime("%Y-%m-%d")
                day_groups[day].append(e)
            else:
                week = datetime.utcfromtimestamp(e["time"]).strftime("%Y-W%W")
                week_groups[week].append(e)

        # Build summary entries for day groups
        summaries = []
        for day, day_entries in sorted(day_groups.items()):
            if len(day_entries) < 2:
                recent.extend(day_entries)
                continue
            reports = [e["report"][:100] for e in day_entries[:10]]
            summary = f"Summary for {day}: {len(day_entries)} check-ins. Topics: {'; '.join(reports[:3])}"
            summaries.append({
                "id": f"sum-{day}",
                "type": "summary",
                "date": day,
                "original_count": len(day_entries),
                "report": summary,
                "time": day_entries[-1]["time"],
            })

        for week, week_entries in sorted(week_groups.items()):
            if len(week_entries) < 2:
                recent.extend(week_entries)
                continue
            reports = [e["report"][:100] for e in week_entries[:10]]
            summary = f"Weekly summary for {week}: {len(week_entries)} check-ins across {len(set(e['date'][:10] for e in week_entries))} days."
            summaries.append({
                "id": f"sum-{week}",
                "type": "summary",
                "date": week,
                "original_count": len(week_entries),
                "report": summary,
                "time": week_entries[-1]["time"],
            })

        # Write back: important + recent + summaries
        all_entries = sorted(important + recent + summaries, key=lambda e: e.get("time", 0))

        with open(self.entries_file, "w") as f:
            for e in all_entries:
                f.write(json.dumps(e) + "\n")

        return len(all_entries)

    def generate_html(self, output_path=None):
        """Generate a dark-themed HTML page of the chronicle."""
        entries = self._read_entries(limit=200)
        path = output_path or self.html_file

        healthy = sum(1 for e in entries[-20:] if e.get("status") in ("ok", "alive"))
        tags_theme = {
            "breakthrough": "tagged-breakthrough",
            "blocker": "tagged-blocker",
            "summary": "tagged-summary",
        }

        html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Chronicle: {self.name}</title>
<style>
body {{ font-family: -apple-system, monospace; max-width: 800px; margin: 2em auto; padding: 1em; background: #0a0a0f; color: #c8c8d0; }}
h1 {{ color: #7a7aff; border-bottom: 1px solid #333; }}
.tile {{ margin: 0.8em 0; padding: 0.4em 1em; border-left: 2px solid #444; background: #12121a; border-radius: 0 4px 4px 0; }}
.tile:hover {{ background: #1a1a2a; }}
.tile .time {{ color: #666; font-size: 0.75em; }}
.tile .q {{ color: #7aafff; font-weight: bold; font-size: 0.85em; }}
.tile .a {{ white-space: pre-wrap; font-size: 0.8em; color: #aaa; line-height: 1.4; }}
.tagged-breakthrough {{ border-left-color: #ff6b6b; }}
.tagged-blocker {{ border-left-color: #ffd93d; }}
.tagged-summary {{ border-left-color: #6bff6b; opacity: 0.6; }}
.footer {{ margin-top: 3em; color: #444; font-size: 0.75em; text-align: center; }}
</style></head><body>
<h1>📋 {self.name}</h1>
<p style="color:#888;font-size:0.85em">{len(entries)} check-ins · summarization after 3 days</p>
<div style="display:flex;gap:0.5em;margin:1em 0;font-size:0.8em">
  <span style="background:#1a1a3a;padding:0.2em 0.5em;border-radius:3px">📊 {len(entries)} entries</span>
  <span style="background:#1a1a3a;padding:0.2em 0.5em;border-radius:3px">✅ {healthy} healthy</span>
</div>
<script>setTimeout(function(){{ location.reload(); }}, 300000);</script>"""

        for e in reversed(entries[-100:]):
            report = e.get("report", "")
            date = e.get("date", "")
            eid = e.get("id", "")
            tags = " ".join(tags_theme.get(t, "") for t in e.get("tags", []))
            entry_type = e.get("type", "checkin")

            html += f'<div class="tile {tags}">'
            html += f'<div class="time">#{eid} · {date}</div>'
            html += f'<div class="a">{report}</div>'
            html += "</div>"

        html += f'<div class="footer">Chronicle: {self.name} · Generated by oracle1-chronicle</div>'
        html += "</body></html>"

        with open(path, "w") as f:
            f.write(html)
        return path
