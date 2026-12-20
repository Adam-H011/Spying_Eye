import sys

sys.path.insert(0, SPECPATH)
from tools.windows_runtime import is_system_runtime

a = Analysis(
    ["eye.py"],
    datas=[("LICENSE", "."), ("licenses", "licenses"), ("THIRD_PARTY_NOTICES.md", ".")],
)
if sys.platform == "win32":
    a.binaries = [entry for entry in a.binaries if not is_system_runtime(entry[0])]

exe = EXE(PYZ(a.pure), a.scripts, a.binaries, a.datas, [],
          name="Spying-Eye", console=True, upx=False)
