# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller 打包配置（单文件模式）
- 隐藏导入 tkinter
- 内置 ffmpeg.exe，无需朋友安装 ffmpeg
- 双击 exe 即可运行，无需解压
"""
import sys
from pathlib import Path

block_cipher = None

# 资源：把 ffmpeg.exe 一起打包进来（这样朋友不用装 ffmpeg）
ffmpeg_path = Path(r"C:/Users/dpkg_/AppData/Local/Microsoft/WinGet/Packages/"
                   r"Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/"
                   r"ffmpeg-8.1.1-full_build/bin/ffmpeg.exe")

# 兼容已发布的旧版资源目录
fallback_ffmpeg = Path(r"D:\WorkBuddy\ts-merge-tool\release\TS合并MP4\_internal\ffmpeg_bin\ffmpeg.exe")

datas = []
if ffmpeg_path.is_file():
    datas.append((str(ffmpeg_path), "ffmpeg_bin"))
elif fallback_ffmpeg.is_file():
    datas.append((str(fallback_ffmpeg), "ffmpeg_bin"))

a = Analysis(
    ['ts_merge_gui.py'],
    pathex=[r'D:\WorkBuddy\ts-merge-tool'],
    binaries=[],
    datas=datas,
    hiddenimports=['tkinter', 'tkinter.ttk', 'tkinter.filedialog',
                   'tkinter.messagebox', 'tkinter.scrolledtext'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='TS合并MP4',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,           # 隐藏控制台窗口
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)
