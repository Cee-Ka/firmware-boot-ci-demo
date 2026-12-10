#!/usr/bin/env python3
import argparse
import os
import selectors
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path


class TestFailure(Exception):
    pass


class TestTimeout(TestFailure):
    pass


class QemuExited(TestFailure):
    pass


class UartTest:
    def __init__(self, process: subprocess.Popen[bytes], uart_log, qemu_stderr):
        self.process = process
        self.uart_log = uart_log
        self.qemu_stderr = qemu_stderr
        self.started = time.monotonic()
        self.selector = selectors.DefaultSelector()
        self.stdout = process.stdout
        self.stderr = process.stderr
        self.pending = bytearray()
        self.lines = []
        if self.stdout is not None:
            self.selector.register(self.stdout, selectors.EVENT_READ, "uart")
        if self.stderr is not None:
            self.selector.register(self.stderr, selectors.EVENT_READ, "stderr")

    def log_uart(self, direction: str, line: str) -> None:
        entry = f"{time.monotonic() - self.started:8.3f} {direction} {line}"
        print(entry, flush=True)
        self.uart_log.write(entry + "\n")
        self.uart_log.flush()

    def wait_for_line(self, expected: str, timeout: float) -> None:
        deadline = time.monotonic() + timeout
        while True:
            while self.lines:
                line = self.lines.pop(0)
                if line == expected:
                    return
            if self.process.poll() is not None:
                raise QemuExited(f"QEMU exited early with status {self.process.returncode}")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TestTimeout(f"Timed out waiting for {expected}")
            events = self.selector.select(remaining)
            for key, _ in events:
                chunk = os.read(key.fileobj.fileno(), 4096)
                if not chunk:
                    self.selector.unregister(key.fileobj)
                    continue
                if key.data == "stderr":
                    self.qemu_stderr.write(chunk)
                    self.qemu_stderr.flush()
                    continue
                self.pending.extend(chunk)
                while b"\n" in self.pending:
                    raw_line, _, rest = self.pending.partition(b"\n")
                    self.pending = bytearray(rest)
                    line = raw_line.decode("ascii", errors="replace").rstrip("\r")
                    self.log_uart("RX", line)
                    self.lines.append(line)

    def close(self) -> None:
        self.selector.close()
        if self.process.poll() is None:
            self.process.terminate()
        try:
            _, stderr = self.process.communicate(timeout=2.0)
        except subprocess.TimeoutExpired:
            self.process.kill()
            _, stderr = self.process.communicate()
        if stderr:
            self.qemu_stderr.write(stderr)
            self.qemu_stderr.flush()


def write_junit(path: Path, elapsed: float, error: Exception | None) -> None:
    suite = ET.Element(
        "testsuite",
        tests="1",
        failures="1" if error else "0",
        errors="0",
        skipped="0",
        time=f"{elapsed:.3f}",
    )
    case = ET.SubElement(suite, "testcase", classname="firmware.uart", name="ping_returns_pong", time=f"{elapsed:.3f}")
    if error:
        failure = ET.SubElement(case, "failure", message=str(error), type=type(error).__name__)
        failure.text = str(error)
    path.parent.mkdir(parents=True, exist_ok=True)
    ET.ElementTree(suite).write(path, encoding="utf-8", xml_declaration=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--elf", required=True, type=Path)
    parser.add_argument("--mode", required=True, choices=("ok", "no_reply"))
    parser.add_argument("--junit", required=True, type=Path)
    parser.add_argument("--uart-log", required=True, type=Path)
    parser.add_argument("--qemu-stderr", required=True, type=Path)
    parser.add_argument("--ready-timeout", type=float, default=5.0)
    parser.add_argument("--reply-timeout", type=float, default=1.0)
    args = parser.parse_args()

    args.uart_log.parent.mkdir(parents=True, exist_ok=True)
    args.qemu_stderr.parent.mkdir(parents=True, exist_ok=True)
    started = time.monotonic()
    error = None
    harness = None
    with args.uart_log.open("w", encoding="utf-8") as uart_log, args.qemu_stderr.open("wb") as qemu_stderr:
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
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0,
            )
        except OSError as caught:
            error = TestFailure(f"QEMU launch failed: {caught}")
        else:
            harness = UartTest(process, uart_log, qemu_stderr)
            try:
                harness.wait_for_line("READY", args.ready_timeout)
                if process.stdin is None:
                    raise TestFailure("QEMU stdin pipe unavailable")
                process.stdin.write(b"PING\n")
                process.stdin.flush()
                harness.log_uart("TX", "PING")
                harness.wait_for_line("PONG", args.reply_timeout)
            except BrokenPipeError:
                error = QemuExited(f"QEMU exited early with status {process.poll()}")
            except TestFailure as caught:
                error = caught
            except Exception as caught:
                error = TestFailure(f"UART test failed: {caught}")
            finally:
                harness.close()

    elapsed = time.monotonic() - started
    if error:
        print(str(error), file=sys.stderr)
        with args.uart_log.open("a", encoding="utf-8") as uart_log:
            entry = f"{elapsed:8.3f} FAIL {error}"
            print(entry, flush=True)
            uart_log.write(entry + "\n")
    write_junit(args.junit, elapsed, error)
    return 1 if error else 0


if __name__ == "__main__":
    raise SystemExit(main())
