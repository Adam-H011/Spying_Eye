"""Linux process CPU and RSS with paired 16 kHz PCM and silent trials."""

import math
import resource
import statistics
import sys
import time
from array import array
from hashlib import sha256

sys.path.insert(0, sys.argv[1])
from spying_eye.analysis import Analyzer, Levels
from spying_eye.config import defaults
from spying_eye.layouts import Scene
from spying_eye.render import render


def trial(active):
    cfg = dict(
        defaults(),
        layout="six",
        theme="kokushibo",
        hd=True,
        pulse=active,
        blink=False,
        glances=False,
    )
    scene = Scene(cfg, 73, 27, 0)
    analyzer = Analyzer()
    block = 0
    total = analysis = 0
    result = sha256()
    for i in range(90):
        now = i / 30
        start = time.process_time_ns()
        levels = Levels()
        if active:
            while block <= i * 50 // 30:
                levels = analyzer.feed(signal[block], block / 50)
                block += 1
            analysis += time.process_time_ns() - start
        scene.pointer(0.7 * math.sin(now * 3), 0.22, False, now)
        rows = render(73, 27, scene.sample(now, levels), cfg)
        total += time.process_time_ns() - start
        result.update("".join(rows).encode())
    return total / 9e7, analysis / 9e7, result.hexdigest()


signal = [
    array(
        "h",
        (
            int(
                18000
                * math.sin(n * math.tau * 110 / 16000)
                * math.exp(-0.08 * (i % 25))
                + 2500 * math.sin(n * math.tau * 2500 / 16000)
            )
            for n in range(i * 320, (i + 1) * 320)
        ),
    )
    for i in range(150)
]
trial(False)
runs = [(mode, trial(mode)) for mode in (False, True, True, False, False, True)]
for active in (False, True):
    group = [row for mode, row in runs if mode == active]
    print(
        "Pulse",
        active,
        "ms/frame",
        round(statistics.median(x[0] for x in group), 3),
        "analysis ms",
        round(statistics.median(x[1] for x in group), 3),
        "digest",
        group[0][2],
    )
print("Peak RSS KiB", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
