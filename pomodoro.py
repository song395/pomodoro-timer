#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
番茄钟 (Pomodoro Timer) — 桌面番茄工作法计时器
工作时间 25 分钟 → 短休息 5 分钟 → 长休息 15 分钟（每 4 个番茄）
"""

import tkinter as tk
from tkinter import ttk, messagebox
import winsound
import threading

# ============================================================
# 常量配置
# ============================================================
WORK_TIME = 25 * 60        # 25 分钟（秒）
SHORT_BREAK = 5 * 60       # 5 分钟
LONG_BREAK = 15 * 60       # 15 分钟
POMODOROS_BEFORE_LONG = 4  # 几个番茄后进入长休息

# 配色方案（暗色主题）
COLOR_WORK = "#FF6B6B"         # 柔和红色 — 工作模式
COLOR_BREAK = "#69DB7C"        # 柔和绿色 — 休息模式
COLOR_BG = "#1E1E2E"           # 深色背景
COLOR_TEXT = "#E0E0E0"         # 主文字
COLOR_MUTED = "#909090"        # 次要文字
COLOR_PROGRESS_BG = "#2E2E3E"  # 进度条底
COLOR_BTN_START = "#FF6B6B"
COLOR_BTN_PAUSE = "#FCC419"
COLOR_BTN_RESET = "#5C5C6E"

FONT_TIMER = ("Consolas", 56, "bold")
FONT_MODE = ("Microsoft YaHei UI", 12, "bold")
FONT_BTN = ("Microsoft YaHei UI", 11)
FONT_TOMATO = ("Segoe UI Emoji", 18)
FONT_PERCENT = ("Consolas", 10)


class PomodoroTimer:
    """番茄钟主应用"""

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🍅 番茄钟")
        self.root.geometry("380x450")
        self.root.resizable(False, False)
        self.root.configure(bg=COLOR_BG)

        # 尝试设置窗口图标（emoji 作为标题已足够）
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # ---- 状态变量 ----
        self.remaining = WORK_TIME       # 剩余秒数
        self.total = WORK_TIME           # 当前模式总秒数
        self.is_running = False          # 是否正在计时
        self.is_paused = False           # 是否已暂停
        self.current_mode = "work"       # "work" | "short_break" | "long_break"
        self.pomodoro_count = 0          # 已完成番茄数
        self._after_id = None            # root.after 的 ID，用于取消

        # ---- 构建 UI ----
        self._build_ui()
        self._update_display()

        # ---- 窗口居中 ----
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = (sw - w) // 2
        y = (sh - h) // 2
        self.root.geometry(f"+{x}+{y}")

        self.root.mainloop()

    # ================================================================
    # UI 构建
    # ================================================================
    def _build_ui(self):
        """构建所有界面组件"""

        # ---- 标题 ----
        self.lbl_title = tk.Label(
            self.root, text="🍅 番 茄 钟",
            font=("Microsoft YaHei UI", 16, "bold"),
            bg=COLOR_BG, fg=COLOR_TEXT
        )
        self.lbl_title.pack(pady=(25, 5))

        # ---- 模式标签 ----
        self.lbl_mode = tk.Label(
            self.root, text="工作中",
            font=FONT_MODE, bg=COLOR_BG, fg=COLOR_WORK
        )
        self.lbl_mode.pack(pady=(0, 5))

        # ---- 计时器显示 ----
        self.frame_timer = tk.Frame(self.root, bg=COLOR_BG)
        self.frame_timer.pack(pady=(5, 0))

        self.lbl_timer = tk.Label(
            self.frame_timer, text="25:00",
            font=FONT_TIMER, bg=COLOR_BG, fg=COLOR_TEXT
        )
        self.lbl_timer.pack()

        # ---- 进度条 ----
        self.frame_progress = tk.Frame(self.root, bg=COLOR_BG)
        self.frame_progress.pack(pady=(10, 2), padx=40, fill=tk.X)

        style = ttk.Style()
        style.theme_use("clam")
        style.configure(
            "work.Horizontal.TProgressbar",
            troughcolor=COLOR_PROGRESS_BG,
            background=COLOR_WORK, bordercolor=COLOR_PROGRESS_BG,
            lightcolor=COLOR_WORK, darkcolor=COLOR_WORK,
            thickness=10
        )
        style.configure(
            "break.Horizontal.TProgressbar",
            troughcolor=COLOR_PROGRESS_BG,
            background=COLOR_BREAK, bordercolor=COLOR_PROGRESS_BG,
            lightcolor=COLOR_BREAK, darkcolor=COLOR_BREAK,
            thickness=10
        )

        # 全局 ttk 样式暗色适配
        style.configure("TProgressbar", thickness=10)

        self.progress = ttk.Progressbar(
            self.frame_progress,
            style="work.Horizontal.TProgressbar",
            mode="determinate", maximum=100, value=100
        )
        self.progress.pack(fill=tk.X)

        # 进度百分比
        self.lbl_percent = tk.Label(
            self.frame_progress, text="100%",
            font=FONT_PERCENT, bg=COLOR_BG, fg=COLOR_MUTED
        )
        self.lbl_percent.place(relx=1.0, rely=1.3, anchor=tk.E)

        # ---- 番茄计数 ----
        self.frame_tomatoes = tk.Frame(self.root, bg=COLOR_BG)
        self.frame_tomatoes.pack(pady=(15, 5), padx=30, fill=tk.X)

        self.lbl_tomato_label = tk.Label(
            self.frame_tomatoes, text="已完成:",
            font=("Microsoft YaHei UI", 9), bg=COLOR_BG, fg=COLOR_MUTED
        )
        self.lbl_tomato_label.pack(anchor=tk.W)

        self.lbl_tomatoes = tk.Label(
            self.frame_tomatoes, text="",
            font=FONT_TOMATO, bg=COLOR_BG, fg=COLOR_TEXT,
            wraplength=320, justify=tk.LEFT
        )
        self.lbl_tomatoes.pack(anchor=tk.W, pady=(2, 0))

        # ---- 按钮区 ----
        self.frame_buttons = tk.Frame(self.root, bg=COLOR_BG)
        self.frame_buttons.pack(pady=(15, 10))

        self.btn_start = tk.Button(
            self.frame_buttons, text="▶  开 始", font=FONT_BTN,
            bg=COLOR_BTN_START, fg="white",
            activebackground="#E05555", activeforeground="white",
            relief=tk.FLAT, padx=22, pady=6,
            cursor="hand2", command=self.start
        )
        self.btn_start.pack(side=tk.LEFT, padx=5)

        self.btn_pause = tk.Button(
            self.frame_buttons, text="⏸  暂 停", font=FONT_BTN,
            bg=COLOR_BTN_PAUSE, fg="#1E1E2E",
            activebackground="#E0A800", activeforeground="#1E1E2E",
            relief=tk.FLAT, padx=22, pady=6,
            cursor="hand2", command=self.pause, state=tk.DISABLED
        )
        self.btn_pause.pack(side=tk.LEFT, padx=5)

        self.btn_reset = tk.Button(
            self.frame_buttons, text="↺  重 置", font=FONT_BTN,
            bg=COLOR_BTN_RESET, fg="white",
            activebackground="#4A4A5C", activeforeground="white",
            relief=tk.FLAT, padx=22, pady=6,
            cursor="hand2", command=self.reset
        )
        self.btn_reset.pack(side=tk.LEFT, padx=5)

        # ---- 底部: 窗口置顶 ----
        self.frame_bottom = tk.Frame(self.root, bg=COLOR_BG)
        self.frame_bottom.pack(pady=(10, 20))

        self.var_topmost = tk.BooleanVar(value=False)
        self.chk_topmost = tk.Checkbutton(
            self.frame_bottom, text="📌 窗口置顶",
            variable=self.var_topmost,
            command=self._toggle_topmost,
            font=("Microsoft YaHei UI", 9),
            bg=COLOR_BG, fg=COLOR_MUTED,
            activebackground=COLOR_BG,
            selectcolor=COLOR_BG,
            cursor="hand2"
        )
        self.chk_topmost.pack()

    # ================================================================
    # 计时逻辑
    # ================================================================
    def start(self):
        """开始或继续倒计时"""
        if self.is_running and not self.is_paused:
            return  # 已经在运行

        if self.is_paused:
            # 继续
            self.is_paused = False
        else:
            # 全新开始
            if self.remaining <= 0:
                self.remaining = self.total

        self.is_running = True
        self._update_button_states()
        self._tick()

    def pause(self):
        """暂停倒计时"""
        if not self.is_running or self.is_paused:
            return

        self.is_paused = True
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None
        self._update_button_states()

    def reset(self):
        """重置到当前模式的初始时长"""
        self.is_running = False
        self.is_paused = False
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None

        self.remaining = self._get_mode_time()
        self.total = self.remaining
        self._update_display()
        self._update_button_states()

    def _tick(self):
        """每秒回调"""
        if not self.is_running or self.is_paused:
            return

        if self.remaining > 0:
            self.remaining -= 1
            self._update_display()
            self._after_id = self.root.after(1000, self._tick)
        else:
            # 计时归零
            self.is_running = False
            self.is_paused = False
            self._update_button_states()
            self._notify()
            self._switch_mode()

    def _switch_mode(self):
        """自动切换到下一模式"""
        if self.current_mode == "work":
            # 完成一个番茄！
            self.pomodoro_count += 1
            if self.pomodoro_count % POMODOROS_BEFORE_LONG == 0:
                self.current_mode = "long_break"
            else:
                self.current_mode = "short_break"
        else:
            # 休息结束 → 回到工作
            self.current_mode = "work"

        self.total = self._get_mode_time()
        self.remaining = self.total
        self._update_display()

    def _get_mode_time(self):
        """返回当前模式对应的总时长（秒）"""
        if self.current_mode == "work":
            return WORK_TIME
        elif self.current_mode == "short_break":
            return SHORT_BREAK
        else:
            return LONG_BREAK

    # ================================================================
    # 通知
    # ================================================================
    def _notify(self):
        """播放提示音 + 弹出消息框"""
        # 用 winsound 播放系统提示音；在后台线程避免阻塞 UI
        def _beep():
            winsound.MessageBeep(winsound.MB_ICONINFORMATION)
            # 额外播放一段自定义音调
            winsound.Beep(880, 150)  # A5
            winsound.Beep(1100, 300)  # C#6

        threading.Thread(target=_beep, daemon=True).start()

        # 弹出消息
        if self.current_mode == "work":
            msg = "🎉 番茄完成！休息一下吧~"
        elif self.current_mode == "short_break":
            msg = "☕ 短休息结束，准备开始新番茄！"
        else:
            msg = "🌿 长休息结束，精力充沛！继续加油！"

        # 置顶消息框
        self.root.attributes("-topmost", True)
        messagebox.showinfo("番茄钟提醒", msg)
        self.root.attributes("-topmost", self.var_topmost.get())

    # ================================================================
    # 显示更新
    # ================================================================
    def _update_display(self):
        """刷新倒计时、进度条、模式标签、番茄标记"""
        # 倒计时文本
        mins, secs = divmod(self.remaining, 60)
        self.lbl_timer.config(text=f"{mins:02d}:{secs:02d}")

        # 进度条
        pct = int(self.remaining / self.total * 100) if self.total > 0 else 0
        self.progress["value"] = pct
        self.lbl_percent.config(text=f"{pct}%")

        # 模式标签 + 配色
        if self.current_mode == "work":
            mode_text = "🔴 工作中"
            accent = COLOR_WORK
            self.progress.configure(style="work.Horizontal.TProgressbar")
        elif self.current_mode == "short_break":
            mode_text = "🟢 短休息"
            accent = COLOR_BREAK
            self.progress.configure(style="break.Horizontal.TProgressbar")
        else:
            mode_text = "🌿 长休息"
            accent = COLOR_BREAK
            self.progress.configure(style="break.Horizontal.TProgressbar")

        self.lbl_mode.config(text=mode_text, fg=accent)
        self.lbl_timer.config(fg=accent)

        # 番茄标记
        full_rows = self.pomodoro_count // 4
        remainder = self.pomodoro_count % 4
        lines = []
        for _ in range(full_rows):
            lines.append("🍅 🍅 🍅 🍅")
        if remainder > 0:
            lines.append(" ".join(["🍅"] * remainder))
        self.lbl_tomatoes.config(text="\n".join(lines) if lines else "—")

    def _update_button_states(self):
        """根据运行状态更新按钮启用/禁用 & 文案"""
        if self.is_running and not self.is_paused:
            self.btn_start.config(text="▶  运行中", state=tk.DISABLED)
            self.btn_pause.config(text="⏸  暂 停", state=tk.NORMAL)
        elif self.is_paused:
            self.btn_start.config(text="▶  继 续", state=tk.NORMAL)
            self.btn_pause.config(text="⏸  暂停中", state=tk.DISABLED)
        else:
            self.btn_start.config(text="▶  开 始", state=tk.NORMAL)
            self.btn_pause.config(text="⏸  暂 停", state=tk.DISABLED)

        self.btn_reset.config(state=tk.NORMAL)

    # ================================================================
    # 辅助功能
    # ================================================================
    def _toggle_topmost(self):
        """切换窗口置顶"""
        self.root.attributes("-topmost", self.var_topmost.get())

    def _on_close(self):
        """关闭窗口确认"""
        if self.is_running:
            ok = messagebox.askyesno(
                "确认退出",
                "番茄钟正在运行中，确定要退出吗？"
            )
            if not ok:
                return
        self.root.destroy()


# ================================================================
# 入口
# ================================================================
if __name__ == "__main__":
    PomodoroTimer()
