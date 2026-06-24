"""
打包前生成便携版 zip：dist/<name>.zip
- 只包含可执行文件 + _internal 目录
- 输出到 D:\\WorkBuddy\\ts-merge-tool\\release\\
"""
import os
import shutil
import zipfile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"D:\WorkBuddy\ts-merge-tool")
SRC = ROOT / "dist" / "TS合并MP4"
RELEASE = ROOT / "release"
RELEASE.mkdir(parents=True, exist_ok=True)

if not SRC.is_dir():
    raise SystemExit(f"找不到 {SRC}，请先 PyInstaller 打包")

stamp = datetime.now().strftime("%Y%m%d_%H%M")
zip_path = RELEASE / f"TS合并MP4_便携版_{stamp}.zip"

with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    for p in SRC.rglob("*"):
        if p.is_file():
            arcname = p.relative_to(SRC.parent)  # 保留 TS合并MP4/ 前缀
            zf.write(p, arcname)

size_mb = zip_path.stat().st_size / 1024 / 1024
print(f"OK: {zip_path}  ({size_mb:.1f} MB)")
