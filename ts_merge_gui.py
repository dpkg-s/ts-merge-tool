"""
TS 批量合并工具
- 选择父目录
- 扫描所有子文件夹，把每个子文件夹内的 .ts 文件按文件名顺序合并
- 支持输出格式选择（mp4 / mkv / avi / mov / ts）
- 支持自定义输出位置
- 使用 ffmpeg concat demuxer，内置 ffmpeg（打包后免安装）
"""

import os
import re
import sys
import shutil
import datetime
import threading
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path


APP_TITLE = "TS 批量合并工具"
DEFAULT_FFMPEG = "ffmpeg"

# 支持的输出格式
OUTPUT_FORMATS = ["mp4", "mkv", "avi", "mov", "ts"]


def natural_key(s: str):
    """自然排序：1.ts, 2.ts, 10.ts"""
    return [int(t) if t.isdigit() else t.lower()
            for t in re.split(r"(\d+)", s)]


def find_ffmpeg() -> str:
    """尝试定位 ffmpeg 可执行文件（PyInstaller 打包后优先用 _internal/ffmpeg_bin）"""
    exe = "ffmpeg.exe" if os.name == "nt" else "ffmpeg"
    # 0) PyInstaller _MEIPASS（打包后路径，最高优先级）
    meipass = getattr(sys, "_MEIPASS", None)
    if meipass:
        bundled = os.path.join(meipass, "ffmpeg_bin", exe)
        if os.path.isfile(bundled):
            return bundled
    # 1) PATH
    p = shutil.which("ffmpeg")
    if p:
        return p
    # 2) 常见安装位置
    candidates = [
        r"C:\ffmpeg\bin\ffmpeg.exe",
        r"C:\Program Files\ffmpeg\bin\ffmpeg.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe\ffmpeg-8.1.1-full_build\bin\ffmpeg.exe"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            return c
    return DEFAULT_FFMPEG


def scan_subdirs(parent: Path):
    """扫描父目录下包含 .ts 文件的子文件夹"""
    result = []
    if not parent.is_dir():
        return result
    for child in sorted(parent.iterdir(), key=lambda x: natural_key(x.name)):
        if not child.is_dir():
            continue
        ts_files = sorted(
            [f for f in child.iterdir() if f.is_file() and f.suffix.lower() == ".ts"],
            key=lambda f: natural_key(f.name),
        )
        if ts_files:
            result.append((child, ts_files))
    return result


def merge_one(ffmpeg: str, subdir: Path, ts_files, output_dir: Path,
              log_cb, progress_cb, reencode: bool, delete_after: bool,
              out_ext: str = "mp4") -> tuple[bool, str]:
    """合并单个子文件夹。返回 (成功, 信息)"""
    output = output_dir / f"{subdir.name}.{out_ext}"
    list_file = subdir / "_concat_list.txt"

    # 写 concat 列表（绝对路径，避免 ffmpeg 找不到）
    try:
        with open(list_file, "w", encoding="utf-8") as f:
            for ts in ts_files:
                p = str(ts.resolve()).replace("'", "'\\''")
                f.write(f"file '{p}'\n")
    except Exception as e:
        return False, f"写列表失败: {e}"

    # 根据输出格式选择 ffmpeg 参数
    if reencode:
        # 重新编码，兼容性最好但慢
        cmd = [ffmpeg, "-y", "-f", "concat", "-safe", "0",
               "-i", str(list_file), "-c:v", "libx264", "-c:a", "aac",
               str(output)]
    else:
        if out_ext == "mp4":
            # mp4 流复制：加 bsf 过滤器确保兼容
            cmd = [ffmpeg, "-y", "-f", "concat", "-safe", "0",
                   "-i", str(list_file), "-c", "copy",
                   "-bsf:v", "h264_mp4toannexb",
                   "-fflags", "+genpts", str(output)]
        else:
            # 其他格式直接复制流
            cmd = [ffmpeg, "-y", "-f", "concat", "-safe", "0",
                   "-i", str(list_file), "-c", "copy",
                   "-fflags", "+genpts", str(output)]

    log_cb(f"\n[开始] {subdir.name}  ({len(ts_files)} 个 .ts  →  .{out_ext})")
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="ignore")
    except FileNotFoundError:
        return False, "ffmpeg 未找到，请先安装 ffmpeg 并加入 PATH"
    except Exception as e:
        return False, f"运行失败: {e}"

    # 清理临时列表
    try:
        list_file.unlink()
    except OSError:
        pass

    if proc.returncode != 0:
        err_tail = (proc.stderr or "")[-800:]
        return False, f"ffmpeg 返回码 {proc.returncode}\n{err_tail}"

    size_mb = output.stat().st_size / 1024 / 1024
    log_cb(f"[完成] {output.name}  ({size_mb:.2f} MB)")

    if delete_after:
        try:
            shutil.rmtree(subdir)
            log_cb(f"[清理] 已删除子文件夹 {subdir.name}")
        except Exception as e:
            log_cb(f"[警告] 删除失败: {e}")

    return True, str(output)


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry("900x780")
        self.minsize(800, 680)

        self.parent_dir = tk.StringVar()
        self.ffmpeg_path = tk.StringVar(value=find_ffmpeg())
        self.reencode = tk.BooleanVar(value=False)
        self.delete_after = tk.BooleanVar(value=False)

        # 输出格式
        self.out_format = tk.StringVar(value="mp4")

        # 输出位置模式：subdir（父目录/子文件夹） or custom（自定义路径）
        self.out_mode = tk.StringVar(value="subdir")
        self.output_subdir_name = tk.StringVar(value="merged")
        self.output_custom_path = tk.StringVar(value="")

        self._build_ui()
        self._check_ffmpeg()

    def _build_ui(self):
        pad = {"padx": 8, "pady": 4}

        # 1. 选择父目录
        top = ttk.LabelFrame(self, text="1. 选择父目录（含子文件夹的根目录）")
        top.pack(fill="x", **pad)
        ttk.Entry(top, textvariable=self.parent_dir).pack(side="left", fill="x", expand=True, padx=6, pady=6)
        ttk.Button(top, text="浏览…", command=self._choose_dir).pack(side="left", padx=4, pady=6)
        ttk.Button(top, text="扫描", command=self._scan).pack(side="left", padx=4, pady=6)

        # ffmpeg 设置
        ff = ttk.LabelFrame(self, text="ffmpeg 设置")
        ff.pack(fill="x", **pad)
        ttk.Entry(ff, textvariable=self.ffmpeg_path).pack(side="left", fill="x", expand=True, padx=6, pady=6)
        ttk.Button(ff, text="自动定位", command=self._auto_locate).pack(side="left", padx=4, pady=6)
        self.ffmpeg_status = ttk.Label(ff, text="", foreground="gray")
        self.ffmpeg_status.pack(side="left", padx=6)

        # 选项 + 格式
        opt = ttk.LabelFrame(self, text="2. 合并选项")
        opt.pack(fill="x", **pad)

        # 第一行：编码选项
        row1 = ttk.Frame(opt)
        row1.pack(fill="x", padx=6, pady=(6, 2))
        ttk.Checkbutton(row1, text="重新编码（兼容性最好，较慢）",
                        variable=self.reencode).pack(side="left", padx=6)
        ttk.Checkbutton(row1, text="合并成功后删除原子文件夹",
                        variable=self.delete_after).pack(side="left", padx=6)

        # 第二行：输出格式
        row2 = ttk.Frame(opt)
        row2.pack(fill="x", padx=6, pady=(2, 6))
        ttk.Label(row2, text="输出格式：").pack(side="left", padx=(6, 2))
        fmt_combo = ttk.Combobox(row2, textvariable=self.out_format,
                                 values=OUTPUT_FORMATS, width=8, state="readonly")
        fmt_combo.pack(side="left", padx=2)
        ttk.Label(row2, text="（mp4 推荐；mkv/avi/mov 通用；ts 保留原格式）",
                  foreground="gray").pack(side="left", padx=6)

        # 3. 输出位置
        out = ttk.LabelFrame(self, text="3. 输出位置")
        out.pack(fill="x", **pad)

        # 子文件夹模式
        row_sub = ttk.Frame(out)
        row_sub.pack(fill="x", padx=6, pady=(6, 2))
        ttk.Radiobutton(row_sub, text="放入父目录下的子文件夹：",
                        variable=self.out_mode, value="subdir",
                        command=self._toggle_outmode).pack(side="left")
        self.subdir_entry = ttk.Entry(row_sub, textvariable=self.output_subdir_name, width=24)
        self.subdir_entry.pack(side="left", padx=4)
        ttk.Label(row_sub, text="（父目录 / 子文件夹名）",
                  foreground="gray").pack(side="left", padx=4)

        # 自定义路径模式
        row_cus = ttk.Frame(out)
        row_cus.pack(fill="x", padx=6, pady=(2, 6))
        ttk.Radiobutton(row_cus, text="自定义输出路径：",
                        variable=self.out_mode, value="custom",
                        command=self._toggle_outmode).pack(side="left")
        self.custom_entry = ttk.Entry(row_cus, textvariable=self.output_custom_path, width=40)
        self.custom_entry.pack(side="left", padx=4, fill="x", expand=True)
        self.custom_browse_btn = ttk.Button(row_cus, text="浏览…", command=self._choose_outdir)
        self.custom_browse_btn.pack(side="left", padx=4)
        out.columnconfigure(0, weight=1)

        self._toggle_outmode()  # 初始化禁用状态

        # 4. 待处理列表
        mid = ttk.LabelFrame(self, text="4. 待合并的子文件夹")
        mid.pack(fill="both", expand=True, **pad)

        cols = ("name", "count", "size_hint")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", selectmode="extended")
        self.tree.heading("name", text="子文件夹")
        self.tree.heading("count", text=".ts 数量")
        self.tree.heading("size_hint", text="首个文件")
        self.tree.column("name", width=320, anchor="w")
        self.tree.column("count", width=80, anchor="center")
        self.tree.column("size_hint", width=280, anchor="w")
        self.tree.pack(side="left", fill="both", expand=True, padx=6, pady=6)

        sb = ttk.Scrollbar(mid, orient="vertical", command=self.tree.yview)
        sb.pack(side="right", fill="y")
        self.tree.configure(yscrollcommand=sb.set)

        # 操作按钮
        btns = ttk.Frame(self)
        btns.pack(fill="x", **pad)
        ttk.Button(btns, text="开始合并", command=self._start_merge).pack(side="left", padx=6)
        ttk.Button(btns, text="清空列表", command=self._clear_list).pack(side="left", padx=6)
        self.progress = ttk.Progressbar(btns, mode="determinate", length=300)
        self.progress.pack(side="left", padx=10)
        self.status = ttk.Label(btns, text="就绪")
        self.status.pack(side="left", padx=6)

        # 底部日志
        logf = ttk.LabelFrame(self, text="日志")
        logf.pack(fill="both", **pad)
        self.log = tk.Text(logf, height=14, wrap="word", state="disabled",
                           bg="#1e1e1e", fg="#dcdcdc", insertbackground="#dcdcdc")
        self.log.pack(fill="both", expand=True, padx=6, pady=6)

    # ---------- helpers ----------
    def _toggle_outmode(self):
        mode = self.out_mode.get()
        if mode == "subdir":
            self.subdir_entry.configure(state="normal")
            self.custom_entry.configure(state="disabled")
            self.custom_browse_btn.configure(state="disabled")
        else:
            self.subdir_entry.configure(state="disabled")
            self.custom_entry.configure(state="normal")
            self.custom_browse_btn.configure(state="normal")

    def _log(self, msg: str):
        self.log.configure(state="normal")
        self.log.insert("end", msg + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")

    def _choose_dir(self):
        d = filedialog.askdirectory(title="选择父目录")
        if d:
            self.parent_dir.set(d)
            self._scan()

    def _choose_outdir(self):
        d = filedialog.askdirectory(title="选择自定义输出目录")
        if d:
            self.output_custom_path.set(d)

    def _auto_locate(self):
        self.ffmpeg_path.set(find_ffmpeg())
        self._check_ffmpeg()

    def _check_ffmpeg(self):
        ff = self.ffmpeg_path.get().strip() or "ffmpeg"
        try:
            r = subprocess.run([ff, "-version"], capture_output=True, text=True, timeout=5)
            if r.returncode == 0:
                first = (r.stdout or "").splitlines()[0] if r.stdout else "ffmpeg"
                self.ffmpeg_status.config(text=f"OK · {first[:60]}", foreground="#2e8b57")
            else:
                self.ffmpeg_status.config(text="未检测到 ffmpeg", foreground="red")
        except (FileNotFoundError, subprocess.TimeoutExpired):
            self.ffmpeg_status.config(text="未检测到 ffmpeg", foreground="red")

    def _clear_list(self):
        self.tree.delete(*self.tree.get_children())

    def _scan(self):
        self._clear_list()
        p = self.parent_dir.get().strip()
        if not p:
            messagebox.showwarning("提示", "请先选择父目录")
            return
        parent = Path(p)
        if not parent.is_dir():
            messagebox.showerror("错误", f"目录不存在：{p}")
            return
        subdirs = scan_subdirs(parent)
        if not subdirs:
            messagebox.showinfo("提示", "没有找到包含 .ts 的子文件夹")
            return
        for sub, tss in subdirs:
            self.tree.insert("", "end", iid=str(sub),
                             values=(sub.name, len(tss), tss[0].name if tss else ""))
        self._log(f"扫描到 {len(subdirs)} 个待合并子文件夹")

    def _start_merge(self):
        items = self.tree.get_children()
        if not items:
            messagebox.showwarning("提示", "列表为空，请先扫描")
            return
        ff = self.ffmpeg_path.get().strip() or "ffmpeg"
        if ff != "ffmpeg" and not Path(ff).is_file():
            r = messagebox.askyesno("提示", f"ffmpeg 路径无效：{ff}\n是否继续尝试？")
            if not r:
                return

        parent = Path(self.parent_dir.get().strip())
        out_ext = self.out_format.get() or "mp4"

        # 解析输出目录
        mode = self.out_mode.get()
        if mode == "subdir":
            sub_name = self.output_subdir_name.get().strip() or "merged"
            sub_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", sub_name).strip(" .")
            if not sub_name:
                sub_name = "merged"
            output_dir = parent / sub_name
        else:
            cpath = self.output_custom_path.get().strip()
            if not cpath:
                messagebox.showwarning("提示", "请先选择自定义输出路径")
                return
            output_dir = Path(cpath)

        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            messagebox.showerror("错误", f"无法创建输出目录：{output_dir}\n{e}")
            self.status.config(text="失败")
            return

        self.progress["maximum"] = len(items)
        self.progress["value"] = 0
        self.status.config(text="处理中…")
        self._log(f"输出目录：{output_dir}  格式：.{out_ext}")

        def worker():
            ok = fail = 0
            reencode = self.reencode.get()
            delete = self.delete_after.get()
            for iid in items:
                sub = Path(iid)
                tss = sorted([f for f in sub.iterdir()
                              if f.is_file() and f.suffix.lower() == ".ts"],
                             key=lambda f: natural_key(f.name))
                success, info = merge_one(ff, sub, tss, output_dir,
                                          self._log, lambda v: None,
                                          reencode, delete, out_ext)
                if success:
                    ok += 1
                else:
                    fail += 1
                    self._log(f"[失败] {sub.name}\n{info}")
                self.progress["value"] += 1
                self.status.config(text=f"完成 {ok+fail}/{len(items)}")
            self._log(f"\n=== 全部结束：成功 {ok}，失败 {fail} ===")
            self.status.config(text=f"完成：成功 {ok}，失败 {fail}")
            messagebox.showinfo("完成", f"合并结束\n成功：{ok}\n失败：{fail}\n输出：{output_dir}")

        threading.Thread(target=worker, daemon=True).start()


def main():
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass
    app = App()
    app.mainloop()


if __name__ == "__main__":
    main()
