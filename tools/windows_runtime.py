"""Leave Microsoft runtime libraries to Windows and the official redistributable."""

from pathlib import PureWindowsPath


def is_system_runtime(path):
    name = PureWindowsPath(path).name.lower()
    return name.endswith(".dll") and name.startswith(
        (
            "api-ms-win-",
            "ext-ms-win-",
            "ucrtbase",
            "vcruntime",
            "msvcp",
            "concrt",
            "vcomp",
        )
    )
