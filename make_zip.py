"""
打包生成单文件 zip：dist/TS合并MP4.exe
- 只包含可执行文件（单文件模式，ffmpeg 已内置）
- 输出到 D:\\WorkBuddy\\ts-merge-tool\\release\\
"""
import zipfile
from pathlib import Path
from datetime import datetime

ROOT = Path(r"D:\WorkBuddy\ts-merge-tool")
EXE = ROOT / "dist" / "TS合并MP4.exe"
RELEASE = ROOT / "release"
RELEASE.mkdir(parents=True, exist_ok=True)

if not EXE.is_file():
    raise SystemExit(f"找不到 {EXE}，请先 PyInstaller 打包（单文件模式）")

stamp = datetime.now().strftime("%Y%m%d_%H%M")
zip_path = RELEASE / f"TS合并MP4_单文件版_{stamp}.zip"

with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
    zf.write(EXE, EXE.name)

size_mb = zip_path.stat().st_size / 1024 / 1024
print(f"OK: {zip_path}  ({size_mb:.1f} MB)")
