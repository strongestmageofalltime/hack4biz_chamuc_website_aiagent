"""So dataset của ban tổ chức với danh sách mã băm ghi trước khi bắt đầu làm. Chỉ đọc."""
import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
base = next(ROOT.glob("H4B*"), None)
if base is None:
    print("Không tìm thấy thư mục dataset")
    raise SystemExit(2)
want = {}
for line in (ROOT / "docs/06-testing/dataset-sha256.txt").read_text(encoding="utf-8-sig").splitlines():
    digest, size, name = line.split("  ", 2)
    want[name] = (digest, int(size))
have = {}
for p in base.rglob("*"):
    if p.is_file():
        with open(p, "rb") as f:
            have[p.relative_to(base).as_posix()] = (hashlib.file_digest(f, "sha256").hexdigest(), p.stat().st_size)
problems = [f"thêm: {n}" for n in have.keys() - want.keys()] + [f"mất: {n}" for n in want.keys() - have.keys()]
problems += [f"đổi: {n}" for n in want.keys() & have.keys() if want[n] != have[n]]
print("\n".join(problems) or f"Dataset nguyên vẹn: {len(have)}/{len(want)} file trùng mã băm")
raise SystemExit(1 if problems else 0)
