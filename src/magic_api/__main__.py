"""Command line entry point.

    python -m magic_api              start the UI and backend, open the browser
    python -m magic_api load-data    load downloaded Scryfall bulk data into SQLite
"""

from __future__ import annotations

import argparse
import signal
import subprocess
import sys
import threading
import time
import webbrowser
from pathlib import Path

from magic_api.utils.config import get, service_url


def _stop(signum, frame):  # noqa: ARG001
    raise KeyboardInterrupt


def run(open_browser: bool) -> int:
    """Run the backend and UI as two uvicorn processes until one exits, Ctrl+C or SIGTERM."""
    signal.signal(signal.SIGTERM, _stop)  # so `kill` also stops the children
    procs = [
        subprocess.Popen(
            [sys.executable, "-m", "uvicorn", target, "--host", get(section, "host"),
             "--port", str(get(section, "port"))]
        )
        for section, target in (("backend", "magic_api.backend.app:app"), ("ui", "magic_api.ui.app:app"))
    ]
    print(f"\nUI:       {service_url('ui')}\nAPI docs: {service_url('backend')}/docs\n")
    if open_browser:
        threading.Timer(1.5, webbrowser.open, [service_url("ui")]).start()
    try:
        while all(p.poll() is None for p in procs):
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            if p.poll() is None:
                p.terminate()
        for p in procs:
            p.wait()
    # Non-zero only if a server died on its own (not because we stopped it).
    return max((p.returncode or 0 for p in procs if p.returncode not in (-signal.SIGTERM, -signal.SIGINT)), default=0)


def load_data(file: Path | None) -> int:
    from magic_api.database import cards

    path = file or cards.find_bulk_file()
    print(f"Loading {path} ...")
    print(f"Loaded {cards.load_bulk(path)} cards ({cards.count()} total in database).")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="magic-api", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command")
    run_p = sub.add_parser("run", help="start the UI and backend (default)")
    run_p.add_argument("--no-browser", action="store_true", help="don't open a browser tab")
    load_p = sub.add_parser("load-data", help="load Scryfall bulk data into the database")
    load_p.add_argument("--file", type=Path, help="JSONL or JSONL.GZ file (default: newest in bulk-data/)")
    args = parser.parse_args(argv)

    if args.command == "load-data":
        return load_data(args.file)
    return run(open_browser=not getattr(args, "no_browser", False))


if __name__ == "__main__":
    sys.exit(main())
