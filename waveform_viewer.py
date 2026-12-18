"""Four-channel viewer for the sea-ice lidar BIN waveform files."""

from __future__ import annotations

import struct
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

import matplotlib
matplotlib.use("TkAgg")
from matplotlib import font_manager
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure


OUTER_MAGIC = bytes.fromhex("0123456789abcdef")
CHANNEL_MAGIC = bytes.fromhex("eb90a55a")
CHANNEL_CODES = (0x0000, 0x0F0F, 0xF0F0, 0xFFFF)
CHANNEL_NAMES = ("A", "B", "C", "D")
CHANNEL_COLORS = ("red", "blue", "green", "black")


def use_chinese_font() -> None:
    """Load an installed Chinese font so Matplotlib labels render correctly."""
    candidates = (
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        Path(r"C:\Windows\Fonts\NotoSansSC-VF.ttf"),
    )
    for font_path in candidates:
        if font_path.exists():
            font_manager.fontManager.addfont(str(font_path))
            matplotlib.rcParams["font.family"] = font_manager.FontProperties(
                fname=str(font_path)
            ).get_name()
            matplotlib.rcParams["axes.unicode_minus"] = False
            return


def locate_frames(data: bytes) -> list[int]:
    offsets: list[int] = []
    position = 0
    while True:
        position = data.find(OUTER_MAGIC, position)
        if position < 0:
            return offsets
        offsets.append(position)
        position += len(OUTER_MAGIC)


def decode_channel(data: bytes, offset: int, frame_end: int):
    if data[offset:offset + 4] != CHANNEL_MAGIC:
        return None
    code, start, length = struct.unpack_from(">HHH", data, offset + 4)
    if code not in CHANNEL_CODES or length == 0 or length > 8192:
        return None
    samples_offset = offset + 10
    if samples_offset + 2 * length > frame_end:
        return None
    samples = struct.unpack_from(f">{length}H", data, samples_offset)
    return code, start, samples


def decode_frame(data: bytes, start: int, end: int):
    channels = {}
    position = start + 88
    while True:
        position = data.find(CHANNEL_MAGIC, position, end)
        if position < 0:
            return channels
        record = decode_channel(data, position, end)
        if record is not None:
            code, sample_start, samples = record
            channels[code] = (sample_start, samples)
        position += len(CHANNEL_MAGIC)


class WaveformViewer:
    def __init__(self, root: tk.Tk, initial_file: str | None = None):
        use_chinese_font()
        self.root = root
        self.root.title("测冰激光雷达波形查看器")
        self.root.geometry("1200x760")
        self.data = b""
        self.frame_offsets: list[int] = []
        self.frame_index = 0
        self.playing = False
        self.delay_ms = tk.IntVar(value=100)
        self.status = tk.StringVar(value="请选择 BIN 文件")

        controls = ttk.Frame(root, padding=8)
        controls.pack(fill="x")
        ttk.Button(controls, text="打开 BIN 文件", command=self.open_file).pack(side="left")
        ttk.Button(controls, text="上一帧", command=lambda: self.show_frame(self.frame_index - 1)).pack(side="left", padx=(12, 3))
        self.play_button = ttk.Button(controls, text="播放", command=self.toggle_play)
        self.play_button.pack(side="left", padx=3)
        ttk.Button(controls, text="下一帧", command=lambda: self.show_frame(self.frame_index + 1)).pack(side="left", padx=3)
        ttk.Label(controls, text="播放间隔 (ms)").pack(side="left", padx=(18, 4))
        ttk.Spinbox(controls, from_=20, to=2000, increment=20, textvariable=self.delay_ms, width=7).pack(side="left")
        ttk.Label(root, textvariable=self.status, padding=(10, 2)).pack(fill="x")

        self.figure = Figure(figsize=(10, 6), dpi=100)
        self.axes = self.figure.add_subplot(111)
        self.axes.set_xlabel("时间：ns")
        self.axes.set_ylabel("AD采样值")
        self.axes.grid(True, linestyle=":", alpha=0.6)
        self.canvas = FigureCanvasTkAgg(self.figure, master=root)
        self.canvas.get_tk_widget().pack(fill="both", expand=True, padx=8, pady=6)

        self.slider = ttk.Scale(root, from_=0, to=0, orient="horizontal", command=self.on_slider)
        self.slider.pack(fill="x", padx=14, pady=(0, 10))
        if initial_file:
            self.load_file(Path(initial_file))

    def open_file(self) -> None:
        filename = filedialog.askopenfilename(
            title="选择雷达 BIN 文件",
            filetypes=(("BIN 文件", "*.bin"), ("所有文件", "*.*")),
        )
        if filename:
            self.load_file(Path(filename))

    def load_file(self, path: Path) -> None:
        try:
            data = path.read_bytes()
        except OSError as error:
            messagebox.showerror("读取失败", str(error))
            return
        offsets = locate_frames(data)
        if len(offsets) < 2:
            messagebox.showerror("格式错误", "没有找到足够的外层帧头。")
            return
        self.data = data
        self.frame_offsets = offsets
        self.frame_index = 0
        self.slider.configure(to=len(offsets) - 1)
        self.slider.set(0)
        self.root.title(f"测冰激光雷达波形查看器 - {path.name}")
        self.show_frame(0)

    def on_slider(self, value: str) -> None:
        if self.frame_offsets:
            self.show_frame(round(float(value)), update_slider=False)

    def show_frame(self, index: int, update_slider: bool = True) -> None:
        if not self.frame_offsets:
            return
        index = max(0, min(index, len(self.frame_offsets) - 1))
        self.frame_index = index
        if update_slider:
            self.slider.set(index)
        start = self.frame_offsets[index]
        end = self.frame_offsets[index + 1] if index + 1 < len(self.frame_offsets) else len(self.data)
        channels = decode_frame(self.data, start, end)

        self.axes.clear()
        plotted = 0
        for code, name, color in zip(CHANNEL_CODES, CHANNEL_NAMES, CHANNEL_COLORS):
            if code not in channels:
                continue
            sample_start, values = channels[code]
            sample_indices = range(sample_start, sample_start + len(values))
            self.axes.plot(sample_indices, values, color=color, linewidth=0.8, label=name)
            plotted += 1
        self.axes.set_xlabel("时间：ns")
        self.axes.set_ylabel("AD采样值")
        self.axes.set_title("")
        self.axes.grid(True, linestyle=":", alpha=0.6)
        if plotted:
            self.axes.legend(loc="upper right")
            self.status.set(f"帧 {index + 1}/{len(self.frame_offsets)}，通道 {plotted}/4")
        else:
            self.status.set(f"帧 {index + 1}/{len(self.frame_offsets)}，未识别到通道波形")
        self.canvas.draw_idle()

    def toggle_play(self) -> None:
        self.playing = not self.playing
        self.play_button.configure(text="暂停" if self.playing else "播放")
        if self.playing:
            self.tick()

    def tick(self) -> None:
        if not self.playing:
            return
        next_index = (self.frame_index + 1) % len(self.frame_offsets)
        self.show_frame(next_index)
        self.root.after(max(20, self.delay_ms.get()), self.tick)


def main() -> None:
    root = tk.Tk()
    WaveformViewer(root, sys.argv[1] if len(sys.argv) > 1 else None)
    root.mainloop()


if __name__ == "__main__":
    main()
