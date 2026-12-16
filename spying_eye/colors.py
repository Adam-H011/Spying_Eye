import re

PRESETS = {
    "Ice blue": "43dbff",
    "Crimson": "ff2647",
    "Amethyst": "b674ff",
    "Emerald": "29ed92",
    "Amber": "ffb21b",
    "Rose": "ff70bd",
    "Glacier": "c4d5ec",
    "Lime": "b5fc39",
}


def parse_color(value):
    value = value.strip().lstrip("#").lower()
    if value in map(str, range(1, len(PRESETS) + 1)):
        return list(PRESETS.values())[int(value) - 1]
    if re.fullmatch("[a-f0-9]{6}", value):
        return value
    for name, code in PRESETS.items():
        if value == name.lower():
            return code
    raise ValueError("Enter a preset number or a six-digit RGB color such as #ff3355.")
