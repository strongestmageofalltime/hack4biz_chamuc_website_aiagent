"""Chạy từng file kiểm thử song song, mỗi file một tiến trình. Thêm tên file để chạy riêng.

    python scripts/run_tests.py [test_api.py]
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
files = [ROOT / "backend/tests" / n for n in sys.argv[1:]] or sorted((ROOT / "backend/tests").glob("test_*.py"))
t0, code = time.time(), 0
procs = [(f, subprocess.Popen([sys.executable, "-B", "-m", "pytest", "-q", "--tb=short", "-W", "ignore::DeprecationWarning", str(f)], cwd=ROOT,
                              stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")) for f in files]
for f, p in procs:
    out, _ = p.communicate()
    code |= p.returncode
    print(f"== {f.name} (mã thoát {p.returncode})\n{out.strip() if p.returncode else out.strip().splitlines()[-1]}")
print(f"Tổng thời gian {time.time() - t0:.0f} giây. {'CÓ LỖI' if code else 'Tất cả đạt'}")
raise SystemExit(code)