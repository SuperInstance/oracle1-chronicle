"""Chronicle CLI — run, report, serve, gc"""

from .chronicle import Chronicle
import subprocess, time, os, sys

def cmd_run(args):
    """10-minute daemon loop."""
    name = args[0] if args else "default"
    c = Chronicle(name)
    print(f"📋 Chronicle [{name}] — 10-minute check-in loop")
    n = 0
    while True:
        n += 1
        # Gather status
        daemons = []
        try:
            r = subprocess.run(["ps", "aux"], capture_output=True, text=True, timeout=5)
            for line in r.stdout.split("\n"):
                if "_room" in line or "chronicle" in line:
                    daemons.append(line.split()[-1] if line.split() else "?")
        except:
            pass

        report = f"Check-in #{n}\nDaemons: {len(daemons)} tracked"

        # Git changes
        try:
            r = subprocess.run(["git", "log", "--since=10 minutes ago", "--oneline"],
                capture_output=True, text=True, timeout=5)
            if r.stdout.strip():
                changes = r.stdout.strip().split("\n")[:3]
                report += "\nChanges: " + "; ".join(c[:60] for c in changes)
        except:
            pass

        c.check_in(report, status="ok" if daemons else "warning")
        
        # GC every 288 check-ins (~2 days at 10min)
        if n % 288 == 0:
            c.summarize()
        
        # HTML every 144 check-ins (~1 day)
        if n % 144 == 0:
            c.generate_html()
        
        print(f"  #{n} — {time.strftime('%H:%M')}")
        time.sleep(600)

def cmd_report(args):
    """File one report."""
    c = Chronicle(args[0] if len(args) > 1 and not args[1].startswith("--") else "default")
    text = " ".join(args) if args else "No message"
    cid = c.check_in(text)
    print(f"Reported: #{cid}")
    c.generate_html()

def cmd_serve(args):
    """Start HTTP server for chronicle HTML."""
    port = int(args[0]) if args and args[0].isdigit() else 4051
    name = "default"
    c = Chronicle(name)
    c.generate_html()

    try:
        import http.server
        import socketserver
        
        chronicle_dir = c.dir
        os.chdir(os.path.dirname(chronicle_dir))

        class Handler(http.server.SimpleHTTPRequestHandler):
            def log_message(self, *a):
                pass
            def do_GET(self):
                if self.path == "/" or self.path == "/checkin-chronicle.html":
                    c.generate_html()
                super().do_GET()

        with socketserver.TCPServer(("", port), Handler) as httpd:
            print(f"Serving chronicle on http://localhost:{port}/checkin-chronicle.html")
            httpd.serve_forever()
    except Exception as e:
        print(f"Serve error: {e}")

def cmd_gc(args):
    """Run garbage collection."""
    c = Chronicle(args[0] if args else "default")
    result = c.summarize()
    print(f"GC: {result} entries after summarization")
    c.generate_html()

def main():
    if len(sys.argv) < 2:
        print("Usage: chronicle <command> [args]")
        print("  run [name]      10-minute check-in loop")
        print("  report <text>   File one report")
        print("  serve [port]    Start web server")
        print("  gc [name]       Run garbage collection")
        return

    cmd = sys.argv[1]
    args = sys.argv[2:]

    commands = {
        "run": cmd_run,
        "report": cmd_report,
        "serve": cmd_serve,
        "gc": cmd_gc,
    }

    if cmd in commands:
        commands[cmd](args)
    else:
        print(f"Unknown command: {cmd}")
