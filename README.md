# TS 批量合并工具

一个 Python + Tkinter 图形界面，把父目录下所有含 `.ts` 文件的子文件夹批量合并为常见视频格式（mp4 / mkv / avi / mov / ts）。基于 `ffmpeg`，内置 ffmpeg 的便携版可免安装即用。

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Platform](https://img.shields.io/badge/Platform-Windows-0078D4?logo=windows&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)
![ffmpeg](https://img.shields.io/badge/Powered_by-ffmpeg-007808?logo=ffmpeg&logoColor=white)

## 特性

- 选一个父目录，自动扫描里面所有含 `.ts` 文件的子文件夹
- 按文件名自然顺序（`1.ts → 2.ts → 10.ts`）合并，避免字母序错乱
- 支持输出格式：**mp4 / mkv / avi / mov / ts**（下拉切换）
- 支持自定义输出位置：父目录/子文件夹 或 任意自定义路径
- 两种合并模式：流复制（默认，更快）/ 重新编码（兼容性最好）
- 可选合并成功后自动删除原子文件夹
- 内置 ffmpeg（PyInstaller 单文件打包，双击即用，无需额外安装）
- 实时日志 + 进度条 + 多任务子线程

## 界面预览

```
┌──────────────────────────────────────────────────────┐
│ 1. 选择父目录（...）    [浏览]  [扫描]                 │
│ 2. ffmpeg 设置       [/path/to/ffmpeg]  [自动定位]    │
│ 3. 合并选项          ☑重新编码  ☑删除原子文件夹        │
│                    输出格式：[mp4 ▼]                  │
│ 4. 输出位置          ○ 父目录/子文件夹名  merged      │
│                    ● 自定义输出路径  D:\outputs [浏览] │
│ 5. 待合并的子文件夹                                     │
│    ┌──────────────────────┬──────┬─────────────┐      │
│    │ 子文件夹              │ 数量  │ 首个文件     │      │
│    │ 文件夹(1)             │   5  │ 1.ts        │      │
│    │ 文件夹(2)             │   3  │ 1.ts        │      │
│    └──────────────────────┴──────┴─────────────┘      │
│  [开始合并]  [清空列表]  ██████░░  完成 1/2            │
│ 日志:                                                  │
│   [开始] 文件夹(1)  (5 个 .ts → .mp4)                  │
│   [完成] 文件夹(1).mp4  (12.34 MB)                     │
└──────────────────────────────────────────────────────┘
```

## 快速开始

### 方式一：直接运行 Python 脚本

需要本机已装 **Python 3.10+** 和 **ffmpeg**。

```powershell
# 1. 装 ffmpeg
winget install Gyan.FFmpeg

# 2. 启动应用
python ts_merge_gui.py
```

### 方式二：使用单文件版（推荐）

从 [Releases](https://github.com/dpkg-s/ts-merge-tool/releases) 下载最新的 zip，解压后双击 `TS合并MP4.exe` 即可。**无需安装 Python 或 ffmpeg**（ffmpeg 已内置到 exe 中）。

## 使用说明

1. 启动后点「浏览」选择父目录（包含若干子文件夹的根目录）
2. 点「扫描」会列出所有含 `.ts` 的子文件夹
3. 选择输出格式、输出位置、是否重新编码、是否删除原子文件夹
4. 点「开始合并」，日志区会实时显示每个子文件夹的处理进度
5. 处理完成后会弹出统计对话框

## 自行打包

```powershell
# 安装 PyInstaller
pip install pyinstaller

# 打包（单文件模式，ffmpeg 自动打入 exe）
pyinstaller --clean --noconfirm build.spec

# 打成 zip（单文件版）
python make_zip.py
```

产物在 `release/TS合并MP4_单文件版_*.zip`。

## 项目结构

```
ts-merge-tool/
├── ts_merge_gui.py     # 主程序（Tkinter GUI）
├── build.spec          # PyInstaller 打包配置
├── make_zip.py         # 打 zip 脚本
├── README.md
├── LICENSE             # MIT
├── .gitignore
└── release/            # 打包产物（不提交）
```

## 依赖

- Python 3.10+
- Tkinter（标准库自带）
- [ffmpeg](https://ffmpeg.org/) - 视频合并核心
- PyInstaller 6.x（仅打包需要）

## 常见问题

**Q: 启动提示「未检测到 ffmpeg」？**  
A: 用 `winget install Gyan.FFmpeg` 安装，或自行下载并将 `bin` 目录加入 `PATH`。单文件版无需此操作。

**Q: mp4 流复制失败怎么办？**  
A: 勾选「重新编码」选项，强制用 libx264 + aac 重编码，兼容性最好但较慢。

**Q: 合并顺序错了？**  
A: 默认按文件名的自然顺序排序（`1.ts, 2.ts, ..., 10.ts`）。如果文件命名不规范，可手动改名前缀。

## License

[MIT](LICENSE)
