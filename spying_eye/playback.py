"""Playback-only sources. Never fall back to the default recording input."""

import json
import os
import select
import shutil
import subprocess
import sys
import threading
import time
from array import array
from contextlib import contextmanager
from math import exp

from .analysis import Analyzer, Levels
from .integration import run_external

ERRORS = (
    OSError,
    ValueError,
    RuntimeError,
    StopIteration,
    KeyError,
    TypeError,
    AttributeError,
    subprocess.SubprocessError,
)


def pactl(*args):
    p = run_external(
        ["pactl", *args],
        capture_output=True,
        timeout=1,
        encoding="utf8",
        errors="replace",
    )
    if p.returncode:
        raise OSError("Playback server unavailable or pactl incompatible")
    return p.stdout.strip()


def monitors(sources):
    return [
        s["name"]
        for s in sources
        if s.get("properties", {}).get("device.class") == "monitor"
        and s["name"].endswith(".monitor")
    ]


@contextmanager
def windows():
    try:
        import pyaudiowpatch as pa
    except ImportError as exc:
        raise OSError(
            "Missing optional PyAudioWPatch (Python installation required)"
        ) from exc
    with pa.PyAudio() as host:
        yield pa, host


def devices():
    if os.name == "nt":
        with windows() as (_, host):
            return [
                d["name"] for d in host.get_loopback_device_info_generator()
            ], host.get_default_wasapi_loopback()["name"]
    if not sys.platform.startswith("linux"):
        raise OSError("Unsupported system")
    if not all(shutil.which(name) for name in ("pactl", "parec")):
        raise OSError("Missing pactl or parec")
    return monitors(json.loads(pactl("-f", "json", "list", "sources"))), pactl(
        "get-default-sink"
    ) + ".monitor"


def select_output(c):
    names, default = devices()
    source = c["source"] if c["source"] != "auto" else default
    if source not in names:
        raise OSError("Playback monitor unavailable")
    return source


def status(c):
    backend = "WASAPI loopback" if os.name == "nt" else "PipeWire-Pulse / PulseAudio"
    try:
        result = "monitor detected: " + select_output(c)
    except ERRORS as exc:
        result = "unavailable: " + str(exc)
    if (
        c["reduced"]
        or not c["intensity"]
        or not c["pulse_themes"].get(c["theme"], True)
    ):
        result += " | suppressed by reduced motion, intensity or theme preference"
    return (
        f"Pulse {'on' if c['pulse'] else 'off'} | {backend} | {c['source']} | {result}"
    )


class Playback:
    def __init__(self, c):
        self.c = c.copy()
        self.stop = threading.Event()
        self.latest = (0, Levels())
        self.message = "Starting"
        self.worker = None

    def __enter__(self):
        if (
            self.c["pulse"]
            and not self.c["reduced"]
            and self.c["intensity"]
            and any(
                self.c["pulse_themes"].get(k or self.c["theme"], True)
                for k in (
                    (self.c["left"], self.c["right"])
                    if self.c["layout"] == "asymmetric"
                    else (self.c["theme"],)
                )
            )
        ):
            self.worker = threading.Thread(target=self.run, daemon=True)
            self.worker.start()
        else:
            self.message = "Inactive"
        return self

    def __exit__(self, *args):
        self.stop.set()
        if self.worker:
            self.worker.join(2.5)

    def sample(self, now):
        stamp, levels = self.latest
        age = now - stamp
        if age < 0.08:
            return levels
        if age > 1 or not levels.volume:
            return Levels()
        return Levels(*(x * exp(-6 * (age - 0.08)) for x in levels[:5]))

    def run(self):
        while not self.stop.is_set():
            try:
                output = select_output(self.c)
                if self.stop.is_set():
                    return
                self.message = output
                if os.name == "nt":
                    self.wasapi(output)
                else:
                    self.linux(output)
            except ERRORS as exc:
                self.message = str(exc)
                self.stop.wait(5)

    def linux(self, output):
        cmd = [
            "parec",
            "--raw",
            "--format=s16ne",
            "--rate=16000",
            "--channels=1",
            "--latency-msec=40",
            "--process-time-msec=20",
            "--device=" + output,
        ]
        env = os.environ.copy()
        if getattr(sys, "frozen", False):
            env["LD_LIBRARY_PATH"] = env.get("LD_LIBRARY_PATH_ORIG", "")
        analyzer = Analyzer(auto=self.c["auto_gain"])
        check = time.monotonic() + 3
        pending = bytearray()
        with subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stdin=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            env=env,
        ) as child:
            try:
                while not self.stop.is_set():
                    if select.select([child.stdout], [], [], 0.08)[0]:
                        data = os.read(child.stdout.fileno(), 4096)
                        if not data:
                            raise OSError("Playback monitor disconnected")
                        pending.extend(data)
                        while len(pending) >= 640:
                            now = time.monotonic()
                            self.latest = (
                                now,
                                analyzer.feed(array("h", pending[:640]), now),
                            )
                            del pending[:640]
                    if time.monotonic() > check:
                        if (
                            self.c["source"] == "auto"
                            and pactl("get-default-sink") + ".monitor" != output
                        ):
                            return
                        check = time.monotonic() + 3
            finally:
                child.terminate()
                try:
                    child.wait(0.3)
                except subprocess.TimeoutExpired:
                    child.kill()

    def wasapi(self, output):
        with windows() as (pa, host):
            device = next(
                d
                for d in host.get_loopback_device_info_generator()
                if d["name"] == output and d["isLoopbackDevice"]
            )
            rate = int(device["defaultSampleRate"])
            channels = device["maxInputChannels"]
            block = rate // 50
            analyzer = Analyzer(rate, self.c["auto_gain"])
            stream = host.open(
                format=pa.paInt16,
                channels=channels,
                rate=rate,
                input=True,
                input_device_index=device["index"],
                frames_per_buffer=block,
            )
            check = time.monotonic() + 3
            try:
                while not self.stop.wait(0.01):
                    if stream.get_read_available() >= block:
                        data = array(
                            "h", stream.read(block, exception_on_overflow=False)
                        )
                        now = time.monotonic()
                        self.latest = now, analyzer.feed(data[::channels], now)
                    if time.monotonic() > check:
                        if (
                            self.c["source"] == "auto"
                            and host.get_default_wasapi_loopback()["name"] != output
                        ):
                            return
                        check = time.monotonic() + 3
            finally:
                stream.close()
