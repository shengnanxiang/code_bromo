# -*- coding: utf-8 -*-
"""运行 bromo_v02.py 并将 stdout 以 UTF-8 原样写入 run_output.txt（规避 PowerShell 重定向的 GBK 转码）"""
import subprocess, sys, os

here = os.path.dirname(os.path.abspath(__file__))
script = os.path.join(here, "bromo_v02.py")
out_file = os.path.join(here, "bromo_v02_run_output.txt")

r = subprocess.run([sys.executable, "-X", "utf8", script], capture_output=True, cwd=here)
with open(out_file, "wb") as f:
    f.write(r.stdout)
    if r.stderr:
        f.write(b"\n--- STDERR ---\n")
        f.write(r.stderr)
print("exit code:", r.returncode)
print("output bytes:", len(r.stdout))
