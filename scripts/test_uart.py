#!/usr/bin/env python3
import argparse
import selectors
import subprocess
import sys
import time
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--elf", required=True, type=Path)
    parser.add_argument("--uart-log", required=True, type=Path)
    parser.add_argument("--qemu-stderr", required=True, type=Path)
    args = parser.parse_args()

    args.uart_log.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    try:
        process = subprocess.Popen(
            [
                "qemu-system-arm",
                "-M", "lm3s6965evb",
                "-kernel", str(args.elf),
                "-display", "none",
                "-monitor", "none",
                "-serial", "stdio",
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=args.qemu_stderr.open("wb"),
            bufsize=0,
        )
    except OSError as error:
        print(f"QEMU launch failed: {error}", file=sys.stderr)
        return 2

    selector = selectors.DefaultSelector()
    assert process.stdout is not None
    selector.register(process.stdout, selectors.EVENT_READ)
    pending = bytearray()
    try:
        deadline = time.monotonic() + 5.0
        with args.uart_log.open("w", encoding="utf-8") as log:
            while time.monotonic() < deadline:
                if process.poll() is not None:
                    print(f"QEMU exited early with status {process.returncode}", file=sys.stderr)
                    return 2
                events = selector.select(max(0.0, deadline - time.monotonic()))
                if not events:
                    break
                for key, _ in events:
                    chunk = key.fileobj.read(4096)
                    if not chunk:
                        continue
                    pending.extend(chunk)
                    while b"\n" in pending:
                        raw_line, _, rest = pending.partition(b"\n")
                        pending = bytearray(rest)
                        line = raw_line.decode("ascii", errors="replace").rstrip("\r")
                        entry = f"{time.monotonic() - started:8.3f} RX {line}"
                        print(entry, flush=True)
                        log.write(entry + "\n")
                        log.flush()
                        if line == "READY":
                            return 0
            print("Timed out waiting for READY", file=sys.stderr)
            return 1
    finally:
        selector.close()
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


if __name__ == "__main__":
    raise SystemExit(main())
