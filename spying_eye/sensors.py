"""Linux-only optional metrics, sampled at most once per five seconds."""

from pathlib import Path


class Sensors:
    def __init__(self, proc=Path("/proc"), power=Path("/sys/class/power_supply")):
        self.proc, self.power = proc, power
        self.last = None
        self.next = 0
        self.level = 0

    def sample(self, now):
        if now < self.next:
            return self.level
        self.next = now + 5
        self.level = 0
        try:
            fields = list(
                map(int, (self.proc / "stat").read_text().splitlines()[0].split()[1:9])
            )
            current = sum(fields), fields[3] + fields[4]
            if self.last:
                total = current[0] - self.last[0]
                if total > 0 and current[1] - self.last[1] < total * 0.15:
                    self.level = 1
            self.last = current
        except (IndexError, ValueError, OSError):
            pass
        try:
            stats = {
                s.split(":")[0]: int(s.split()[1])
                for s in (self.proc / "meminfo").read_text().splitlines()
                if s.startswith(("MemAvailable:", "MemTotal:"))
            }
            if stats["MemAvailable"] < stats["MemTotal"] * 0.09:
                self.level = 1
        except (KeyError, IndexError, OSError, ValueError):
            pass
        try:
            for path in self.power.glob("BAT*"):
                if (path / "status").read_text().strip() == "Discharging" and int(
                    (path / "capacity").read_text()
                ) <= 15:
                    self.level = -1
        except (OSError, ValueError):
            pass
        return self.level
