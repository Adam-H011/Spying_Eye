"""Isolated renderer timings. Use a Python zip app as argv[1]."""

import resource
import statistics
import subprocess
import sys
import time

sys.path.insert(0, sys.argv[1])
from spying_eye.analysis import Levels
from spying_eye.config import defaults
from spying_eye.motion import Motion
from spying_eye.reactive import Reaction
from spying_eye.render import render


def bench(layout, hd):
    c = dict(defaults(), theme="kokushibo", layout=layout, hd=hd)
    w, h = {
        "single": (35, 11),
        "dual": (73, 11),
        "asymmetric": (73, 11),
        "six": (73, 27),
    }[layout]
    if layout == "asymmetric":
        c.update(left="sharingan", right="rinnegan")
    m = Motion(c, seed=2)
    rx = Reaction()
    if layout != "single":
        from spying_eye.layouts import Scene

        scene = Scene(c, w, h, 0)
    prev = []
    times = []
    size = 0
    start = time.process_time()
    for i in range(45):
        now = i / 30
        levels = Levels(0.42, 0.37, 0.26, 0.2, 0.6 if i % 15 == 0 else 0)
        tick = time.perf_counter()
        if layout == "single":
            m.pointer(i / 30 - 0.7, 0.12, False, now)
            f = rx.apply(m.sample(now), c, levels, now)
        else:
            scene.pointer(i / 30 - 0.7, 0.12, False, now)
            f = scene.sample(now, levels)
        rows = render(w, h, f, c)
        times.append((time.perf_counter() - tick) * 1000)
        size += sum(
            len(row.encode())
            for j, row in enumerate(rows)
            if not prev or prev[j] != row
        )
        prev = rows
    print(
        layout,
        "HD" if hd else "ASCII",
        round(statistics.mean(times), 2),
        round((time.process_time() - start) / 45 * 3000, 1),
        round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
        round(size / 1024 / 1.5, 1),
    )


if len(sys.argv) > 2:
    bench(sys.argv[2], int(sys.argv[3]))
else:
    start = time.perf_counter()
    for _ in range(5):
        subprocess.check_output([sys.executable, sys.argv[1], "--version"])
    print("startup ms", (time.perf_counter() - start) * 200, flush=True)
    for layout in (
        ["single"] if "v23" in sys.argv[1] else ["single", "dual", "asymmetric", "six"]
    ):
        for hd in (0, 1):
            subprocess.run(
                [sys.executable, __file__, sys.argv[1], layout, str(hd)], check=True
            )
