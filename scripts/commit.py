"""Lưu mốc git cục bộ bằng dulwich vì máy chưa cài git. Không push, không sửa lịch sử.

    python scripts/commit.py "nội dung"
"""
import sys
from pathlib import Path

from dulwich import porcelain
from dulwich.repo import Repo

ROOT = Path(__file__).resolve().parent.parent
sys.stdout.reconfigure(encoding="utf-8")
WHO = b"VietHung <178550230+VietHung-ad@users.noreply.github.com>"
repo = Repo(str(ROOT)) if (ROOT / ".git").exists() else porcelain.init(str(ROOT))
porcelain.add(repo)
staged = porcelain.status(repo).staged
names = sorted(n.decode() if isinstance(n, bytes) else n for group in staged.values() for n in group)
bad = [n for n in names if n == ".env" or n.startswith((".venv/", "var/", "DUA_LEN_GITHUB/")) or n.endswith((".db", ".log"))]
if bad:
    print("DỪNG, có file không được lưu:", bad)
    raise SystemExit(1)
if not names:
    print("Không có thay đổi")
    raise SystemExit(0)
message = sys.argv[1] + "\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n"
sha = porcelain.commit(repo, message=message.encode(), author=WHO, committer=WHO)
print(f"{sha.decode()[:10]}: {len(names)} file")
print("\n".join(names))
