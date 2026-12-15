"""双击运行。仅使用 Python 标准库，独立于带宽调试软件。"""
import re
import tkinter as tk
import unicodedata
from fractions import Fraction
from heapq import nsmallest
from itertools import combinations, combinations_with_replacement


# 库存按原清单以 kΩ 录入，计算统一用 Ω。
STOCK_K = """
1 1.2 1.3 1.5 1.6 1.8 2 2.2 2.7 3 3.3 3.6 3.9 4.3 4.7 5.1 5.6 6.2 6.8 7.5 8.2 9.1
10 11 12 13 15 16 18 20 22 24 27 30 33 36 39 43 47 51 56 62 68 75 82 91
100 110 120 130 150 160 180 200 220 240 270 300 330 360 390 430 470 510 560 620 680 750 820 910
1000 1200 1300 1500 1600 1800 2000 2200 2400 2700 3000 3300 3600 3900 4300 4700 5100 5600 6200 6800 7500 8200 9100 10000
"""
STOCK = tuple(int(Fraction(k) * 1000) for k in STOCK_K.split())


def parse_target(text):
    text = unicodedata.normalize("NFKC", text).strip()
    pattern = r"([0-9]+(?:\.[0-9]*)?|\.[0-9]+)\s*([kKM]?)\s*(?:Ω|(?i:ohms?))?"
    match = re.fullmatch(pattern, text)
    if not match or len(text) > 30:
        raise ValueError("请输入正数，例如 4700、4.7k 或 1.2M（兆欧请用大写 M）")
    target = Fraction(match[1]) * {"": 1, "k": 1000, "K": 1000, "M": 1000000}[match[2]]
    if target <= 0:
        raise ValueError("目标阻值必须大于 0 Ω")
    return target


def parallel(parts):
    """用分数计算等效阻值，避免浮点舍入影响相同阻值的排序。"""
    a, b = parts[:2]
    if len(parts) == 2:
        return Fraction(a * b, a + b)
    c = parts[2]
    return Fraction(a * b * c, a * b + (a + b) * c)


def find_matches(target, repeat=True):
    choices = combinations_with_replacement if repeat else combinations
    results = []
    for size, count in ((2, 1), (3, 2)):
        # 同一目标下，按绝对偏差排序和按相对误差的绝对值排序等价。
        best = nsmallest(count, choices(STOCK, size), key=lambda rs: abs(parallel(rs) - target))
        for parts in best:
            value = parallel(parts)
            results.append((parts, value, (value - target) * 100 / target))
    return results


def error_text(percent):
    if percent == 0:
        return "0%"
    if abs(percent) < Fraction(1, 10000) or abs(percent) >= 10000:
        return f"{float(percent):+.3g}%"
    # 超出 1% 的结果不能因四舍五入而显示为刚好达标。
    if abs(percent) > 1 and round(abs(percent), 4) == 1:
        return "> +1%" if percent > 0 else "< -1%"
    return f"{float(percent):+.4f}%"


INK, MUTED, LINE = "#162f40", "#506779", "#dce5eb"
TEAL, AMBER, WHITE = "#00766b", "#ad500b", "#ffffff"
FONT = "Microsoft YaHei UI"


class Calculator:
    def __init__(self, root):
        root.title("电阻并联计算器")
        root.resizable(False, False)
        root.configure(bg=WHITE, padx="16p", pady="13p")
        self.target = tk.StringVar()
        self.repeat = tk.BooleanVar(value=True)

        def label(parent, text, size=10, color=INK, bold=False, **kw):
            return tk.Label(parent, text=text, fg=color, bg=parent["bg"], bd=0,
                            font=(FONT, size, "bold" if bold else "normal"), **kw)

        header = tk.Frame(root, bg=WHITE)
        header.pack(fill="x")
        label(header, "电阻并联计算器", 15, bold=True).pack(side="left")
        label(header, f"0603    /    ±1%    /    {len(STOCK)} 种阻值", 10, MUTED).pack(side="right")

        form = tk.Frame(root, bg=WHITE)
        form.pack(fill="x", pady=("14p", "4p"))
        label(form, "目标阻值", 11, bold=True).pack(side="left", padx=(0, "10p"))
        box = tk.Frame(form, bg=WHITE, highlightbackground=TEAL, highlightthickness=1, padx="6p")
        box.pack(side="left", fill="both", expand=True)
        self.entry = tk.Entry(box, textvariable=self.target, font=("Segoe UI", 14),
                              fg=INK, bg=WHITE, relief="flat", insertbackground=TEAL)
        self.entry.pack(fill="both", expand=True, ipady="4p")
        self.button = tk.Button(form, text="计算", command=self.calculate, font=(FONT, 11, "bold"),
                                fg=WHITE, bg=TEAL, activebackground="#005e56", activeforeground=WHITE,
                                bd=0, padx="24p", cursor="hand2")
        self.button.pack(side="right", fill="y", padx=("8p", 0))
        options = tk.Frame(root, bg=WHITE)
        options.pack(fill="x")
        label(options, "默认单位 Ω，可输入 4700、4.7k 或 1.2M", 9, MUTED).pack(side="left")
        tk.Checkbutton(options, text="同一阻值可用多颗", variable=self.repeat, font=(FONT, 9),
                       fg=MUTED, bg=WHITE, activebackground=WHITE, cursor="hand2").pack(side="right")

        table = tk.Frame(root, bg=LINE, padx=1, pady=1)
        table.pack(fill="x", pady=("12p", "9p"))
        self.rows = []
        for i, name in enumerate(("方案", "两并", "三并 ①", "三并 ②")):
            texts = (name, "并联组合 (kΩ)", "等效阻值 (Ω)", "标称误差") if not i else (name, "—", "—", "—")
            cells = []
            for j, (title, width) in enumerate(zip(texts, (7, 23, 15, 12))):
                cell = label(table, title, 10, INK if i else MUTED, i > 0 and j == 2,
                             width=0 if i else width, anchor="w" if j < 2 else "e",
                             padx="6p", pady="8p" if i else "6p")
                cell.configure(bg=WHITE if i else "#edf4f7")
                cell.grid(row=i, column=j, sticky="nsew", pady=(1 if i else 0, 0))
                cells.append(cell)
            if i:
                self.rows.append(cells[1:])
        self.status = label(root, "", 10, TEAL, True)
        self.status.pack(anchor="w")
        label(root, "按标称值匹配。电阻本身有 ±1% 公差，建议焊接前实测并联阻值。", 9, MUTED).pack(
            anchor="w", pady=("4p", 0))

        self.target.trace_add("write", self.reset)
        self.repeat.trace_add("write", self.reset)
        self.reset()
        root.bind("<Return>", self.calculate)
        root.bind("<KP_Enter>", self.calculate)
        self.entry.focus_set()

    def reset(self, *_):
        for row in self.rows:
            for cell in row:
                cell.configure(text="—", fg=MUTED)
        self.status.configure(text="输入目标阻值后，点击“计算”或按回车键。", fg=MUTED)

    def calculate(self, event=None):
        try:
            target = parse_target(self.target.get())
        except ValueError as exc:
            self.status.configure(text=str(exc), fg=AMBER)
        else:
            hits = 0
            for cells, (parts, value, error) in zip(self.rows, find_matches(target, self.repeat.get())):
                good = abs(error) <= 1
                hits += good
                cells[0].configure(text="  ∥  ".join(f"{r / 1000:g}" for r in parts), fg=INK)
                cells[1].configure(text=f"{float(value):.4f}".rstrip("0").rstrip("."), fg=INK)
                cells[2].configure(text=error_text(error), fg=TEAL if good else AMBER)
            message = f"目标 {float(target):.12g} Ω    ·    {hits} / 3 组标称误差在 ±1% 以内"
            if hits < 3:
                message += "，橙色为超差方案"
            self.status.configure(text=message, fg=TEAL if hits == 3 else AMBER)
        self.entry.focus_set()
        self.entry.selection_range(0, "end")


if __name__ == "__main__":
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    window = tk.Tk()
    Calculator(window)
    window.mainloop()
