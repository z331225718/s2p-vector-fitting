"""
generate_visuals_v2.py -- Generate all high-DPI teaching diagrams, data plots,
and animated GIFs for the foundational Vector Fitting + 884.pdf slide deck.

All outputs go to figs_v2/.
"""

from __future__ import annotations

import io
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
PROJ = HERE.parent
OUT = PROJ / "out"
FIG = PROJ / "figs_v2"
FIG.mkdir(exist_ok=True)

# Clean typography with Chinese support on Windows
plt.rcParams.update({
    "font.sans-serif": ["Microsoft YaHei", "SimHei", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.dpi": 200,
    "savefig.dpi": 200,
    "font.size": 10,
    "axes.edgecolor": "#64748b",
    "axes.linewidth": 0.9,
    "axes.grid": True,
    "grid.color": "#e2e8f0",
    "grid.linewidth": 0.7,
    "legend.frameon": True,
    "legend.facecolor": "white",
    "legend.edgecolor": "#cbd5e1",
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.12,
})

# Cohesive palette
NAVY = "#0f172a"
SLATE = "#475569"
MUTED = "#94a3b8"
RED = "#dc2626"
RED_BG = "#fef2f2"
BLUE = "#2563eb"
BLUE_BG = "#eff6ff"
GREEN = "#059669"
GREEN_BG = "#ecfdf5"
AMBER = "#d97706"
AMBER_BG = "#fffbeb"
PURPLE = "#7c3aed"
PURPLE_BG = "#f5f3ff"
BG = "#ffffff"
CARD = "#f8fafc"
BORDER = "#cbd5e1"


def save_png(fig, name: str):
    p = FIG / name
    fig.savefig(p, facecolor=BG)
    plt.close(fig)
    print(f"  [PNG] {name}")


def fig_to_pil(fig, dpi=140) -> Image.Image:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, facecolor=BG)
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf).convert("RGBA").convert("P", palette=Image.ADAPTIVE, colors=256)


def save_gif(frames: list[Image.Image], name: str, durations: list[int] | int):
    p = FIG / name
    frames[0].save(
        p,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print(f"  [GIF] {name} ({len(frames)} frames, {p.stat().st_size/1024:.0f} KB)")


# ---------------------------------------------------------------------------
# Circuit drawing primitives (schematic quality!)
# ---------------------------------------------------------------------------
def draw_box(ax, x, y, w, h, text, fc=CARD, ec=NAVY, tc=NAVY, fontsize=10, lw=1.4, bold=False, sub=None, zorder=3):
    box = FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
        facecolor=fc, edgecolor=ec, linewidth=lw, zorder=zorder
    )
    ax.add_patch(box)
    if sub:
        ax.text(x + w / 2, y + h * 0.62, text, ha="center", va="center",
                fontsize=fontsize, color=tc, fontweight="bold" if bold else "normal", zorder=zorder + 1)
        ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center",
                fontsize=fontsize - 1.5, color=SLATE, zorder=zorder + 1)
    elif text:
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
                fontsize=fontsize, color=tc, fontweight="bold" if bold else "normal", zorder=zorder + 1)


def draw_arrow(ax, x1, y1, x2, y2, color=SLATE, lw=1.6, rad=0.0, text=None, text_offset=(0, 0.2), fontsize=9):
    arr = FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>,head_length=6,head_width=3.5",
        connectionstyle=f"arc3,rad={rad}",
        color=color, linewidth=lw, zorder=5
    )
    ax.add_patch(arr)
    if text:
        mx, my = (x1 + x2) / 2 + text_offset[0], (y1 + y2) / 2 + text_offset[1]
        ax.text(mx, my, text, ha="center", va="center", fontsize=fontsize, color=color, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.16", fc="white", ec="none", alpha=0.9), zorder=6)


def draw_resistor_h(ax, x1, x2, y, label="", color=NAVY, lw=1.6, dy=0.14, label_dy=0.28, fontsize=9):
    xm = (x1 + x2) / 2
    L = x2 - x1
    w = min(L * 0.55, 0.9)
    xa, xb = xm - w / 2, xm + w / 2
    ax.plot([x1, xa], [y, y], color=color, lw=lw, zorder=3)
    ax.plot([xb, x2], [y, y], color=color, lw=lw, zorder=3)
    rect = patches.Rectangle((xa, y - dy), w, 2 * dy, fc=BG, ec=color, lw=lw, zorder=4)
    ax.add_patch(rect)
    if label:
        ax.text(xm, y + label_dy, label, ha="center", va="bottom" if label_dy > 0 else "top",
                fontsize=fontsize, color=color, fontweight="bold", zorder=5)


def draw_resistor_v(ax, x, y1, y2, label="", color=NAVY, lw=1.6, dx=0.14, label_dx=0.25, fontsize=9):
    ym = (y1 + y2) / 2
    H = abs(y2 - y1)
    h = min(H * 0.55, 0.9)
    ya, yb = ym - h / 2, ym + h / 2
    ylo, yhi = min(y1, y2), max(y1, y2)
    ax.plot([x, x], [ylo, ya], color=color, lw=lw, zorder=3)
    ax.plot([x, x], [yb, yhi], color=color, lw=lw, zorder=3)
    rect = patches.Rectangle((x - dx, ya), 2 * dx, h, fc=BG, ec=color, lw=lw, zorder=4)
    ax.add_patch(rect)
    if label:
        ax.text(x + label_dx, ym, label, ha="left" if label_dx > 0 else "right", va="center",
                fontsize=fontsize, color=color, fontweight="bold", zorder=5)


def draw_inductor_h(ax, x1, x2, y, label="", color=NAVY, lw=1.6, r=0.13, n_loops=4, label_dy=0.28, fontsize=9):
    xm = (x1 + x2) / 2
    w = min((x2 - x1) * 0.62, 2 * r * n_loops)
    r = w / (2 * n_loops)
    xa, xb = xm - w / 2, xm + w / 2
    ax.plot([x1, xa], [y, y], color=color, lw=lw, zorder=3)
    ax.plot([xb, x2], [y, y], color=color, lw=lw, zorder=3)
    t = np.linspace(0, np.pi, 24)
    for k in range(n_loops):
        cx = xa + (2 * k + 1) * r
        ax.plot(cx - r * np.cos(t), y + r * 1.15 * np.sin(t), color=color, lw=lw, zorder=4)
    if label:
        ax.text(xm, y + label_dy, label, ha="center", va="bottom" if label_dy > 0 else "top",
                fontsize=fontsize, color=color, fontweight="bold", zorder=5)


def draw_inductor_v(ax, x, y1, y2, label="", color=NAVY, lw=1.6, r=0.11, n_loops=4, label_dx=0.24, fontsize=9):
    ym = (y1 + y2) / 2
    ylo, yhi = min(y1, y2), max(y1, y2)
    h = min((yhi - ylo) * 0.62, 2 * r * n_loops)
    r = h / (2 * n_loops)
    ya, yb = ym - h / 2, ym + h / 2
    ax.plot([x, x], [ylo, ya], color=color, lw=lw, zorder=3)
    ax.plot([x, x], [yb, yhi], color=color, lw=lw, zorder=3)
    t = np.linspace(0, np.pi, 24)
    for k in range(n_loops):
        cy = ya + (2 * k + 1) * r
        ax.plot(x + r * 1.15 * np.sin(t), cy - r * np.cos(t), color=color, lw=lw, zorder=4)
    if label:
        ax.text(x + label_dx, ym, label, ha="left" if label_dx > 0 else "right", va="center",
                fontsize=fontsize, color=color, fontweight="bold", zorder=5)


def draw_capacitor_h(ax, x1, x2, y, label="", color=NAVY, lw=1.7, gap=0.10, plate=0.22, label_dy=0.30, fontsize=9):
    xm = (x1 + x2) / 2
    ax.plot([x1, xm - gap / 2], [y, y], color=color, lw=lw, zorder=3)
    ax.plot([xm + gap / 2, x2], [y, y], color=color, lw=lw, zorder=3)
    ax.plot([xm - gap / 2, xm - gap / 2], [y - plate, y + plate], color=color, lw=lw + 0.5, zorder=4)
    ax.plot([xm + gap / 2, xm + gap / 2], [y - plate, y + plate], color=color, lw=lw + 0.5, zorder=4)
    if label:
        ax.text(xm, y + label_dy, label, ha="center", va="bottom" if label_dy > 0 else "top",
                fontsize=fontsize, color=color, fontweight="bold", zorder=5)


def draw_capacitor_v(ax, x, y1, y2, label="", color=NAVY, lw=1.7, gap=0.10, plate=0.22, label_dx=0.30, fontsize=9):
    ym = (y1 + y2) / 2
    ylo, yhi = min(y1, y2), max(y1, y2)
    ax.plot([x, x], [ylo, ym - gap / 2], color=color, lw=lw, zorder=3)
    ax.plot([x, x], [ym + gap / 2, yhi], color=color, lw=lw, zorder=3)
    ax.plot([x - plate, x + plate], [ym - gap / 2, ym - gap / 2], color=color, lw=lw + 0.5, zorder=4)
    ax.plot([x - plate, x + plate], [ym + gap / 2, ym + gap / 2], color=color, lw=lw + 0.5, zorder=4)
    if label:
        ax.text(x + label_dx, ym, label, ha="left" if label_dx > 0 else "right", va="center",
                fontsize=fontsize, color=color, fontweight="bold", zorder=5)


def draw_ground(ax, x, y, color=NAVY, lw=1.5, scale=1.0):
    ax.plot([x, x], [y, y - 0.22 * scale], color=color, lw=lw, zorder=3)
    ax.plot([x - 0.26 * scale, x + 0.26 * scale], [y - 0.22 * scale, y - 0.22 * scale], color=color, lw=lw, zorder=3)
    ax.plot([x - 0.16 * scale, x + 0.16 * scale], [y - 0.34 * scale, y - 0.34 * scale], color=color, lw=lw, zorder=3)
    ax.plot([x - 0.07 * scale, x + 0.07 * scale], [y - 0.46 * scale, y - 0.46 * scale], color=color, lw=lw, zorder=3)


def draw_node(ax, x, y, color=NAVY, r=0.06, filled=True):
    c = patches.Circle((x, y), r, fc=color if filled else BG, ec=color, lw=1.5, zorder=6)
    ax.add_patch(c)


# ---------------------------------------------------------------------------
# 1. Roadmap diagram
# ---------------------------------------------------------------------------
def make_roadmap():
    fig, ax = plt.subplots(figsize=(11.5, 4.4))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.5)
    ax.axis("off")

    steps = [
        ("① 模型出发点", "LTI 系统 → 有理函数", "微分方程 → 拉氏变换\n极点-留数部分分式", BLUE, BLUE_BG),
        ("② 拟合方法", "Vector Fitting", "乘 σ(s) 线性化求极点\n特征值迭代 + 稳定翻转", PURPLE, PURPLE_BG),
        ("③ 电路综合", "极点-留数 → R/L/C", "S→Y 映射 Π 型拓扑\n逐项综合后并联组装", RED, RED_BG),
        ("④ 电容算例", "Murata .s2p 实测验证", "skrf 求解 → 12 条支路\n频域/时域对比官方 .mod", GREEN, GREEN_BG),
        ("⑤ 多端口扩展", "大 S 参数与 IdEM", "差分 4 端口 → 163 端口\n共享极点与无源性加强", AMBER, AMBER_BG),
    ]
    w, h = 2.0, 2.5
    xs = [0.25, 2.6, 4.95, 7.3, 9.65]
    for i, (tag, title, desc, col, bg) in enumerate(steps):
        x = xs[i]
        # Top badge
        draw_box(ax, x + 0.15, 3.25, w - 0.3, 0.52, tag, fc=col, ec=col, tc=BG, fontsize=10, bold=True)
        # Main card
        box = FancyBboxPatch((x, 0.75), w, h, boxstyle="round,pad=0.02,rounding_size=0.14",
                             fc=bg, ec=col, lw=1.8, zorder=2)
        ax.add_patch(box)
        ax.text(x + w / 2, 2.55, title, ha="center", va="center", fontsize=11, color=NAVY, fontweight="bold", zorder=4)
        ax.plot([x + 0.2, x + w - 0.2], [2.15, 2.15], color=col, lw=0.8, alpha=0.45, zorder=3)
        ax.text(x + w / 2, 1.45, desc, ha="center", va="center", fontsize=9.2, color=SLATE, linespacing=1.55, zorder=4)
        if i < len(steps) - 1:
            draw_arrow(ax, x + w + 0.04, 2.0, xs[i + 1] - 0.04, 2.0, color=SLATE, lw=2.0)

    ax.text(6.0, 0.25, "本次分享主线：梳理「物理电路 - 数学有理函数 - SPICE 等效电路」之间的转换链路，供大家讨论参考。",
            ha="center", va="center", fontsize=10.3, color=NAVY, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.35", fc=CARD, ec=BORDER, lw=1.0))
    save_png(fig, "v2_01_roadmap.png")


# ---------------------------------------------------------------------------
# 2. LTI -> ODE -> Laplace -> Rational -> Partial Fractions
# ---------------------------------------------------------------------------
def make_lti_to_rational():
    fig, ax = plt.subplots(figsize=(11.5, 4.8))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.0)
    ax.axis("off")

    # 4 visual stages connected left-to-right
    # Stage 1: RLC circuit
    draw_box(ax, 0.2, 1.2, 2.4, 3.2, "", fc=BLUE_BG, ec=BLUE, lw=1.6)
    ax.text(1.4, 4.05, "① 集总 LTI 电路", ha="center", va="center", fontsize=10.5, color=BLUE, fontweight="bold")
    draw_resistor_h(ax, 0.45, 1.15, 3.2, "R", color=NAVY, dy=0.11, label_dy=0.18, fontsize=8.5)
    draw_inductor_h(ax, 1.15, 1.85, 3.2, "L", color=NAVY, r=0.09, n_loops=3, label_dy=0.18, fontsize=8.5)
    draw_capacitor_h(ax, 1.85, 2.35, 3.2, "C", color=NAVY, gap=0.07, plate=0.17, label_dy=0.22, fontsize=8.5)
    ax.text(1.4, 2.15, "u = R·i\nu = L·di/dt\ni = C·du/dt", ha="center", va="center", fontsize=9.2, color=NAVY, linespacing=1.55)
    ax.text(1.4, 1.45, "线性 + 时不变", ha="center", va="center", fontsize=8.8, color=BLUE, fontweight="bold")

    draw_arrow(ax, 2.65, 2.8, 3.1, 2.8, color=SLATE, lw=2.0, text="KCL/KVL", text_offset=(0, 0.3), fontsize=8.5)

    # Stage 2: ODE
    draw_box(ax, 3.15, 1.2, 2.6, 3.2, "", fc=CARD, ec=SLATE, lw=1.6)
    ax.text(4.45, 4.05, "② 常系数微分方程", ha="center", va="center", fontsize=10.5, color=NAVY, fontweight="bold")
    ax.text(4.45, 3.05, r"$a_n\frac{d^n y}{dt^n}+\cdots+a_0 y$", ha="center", va="center", fontsize=10, color=NAVY)
    ax.text(4.45, 2.55, "=", ha="center", va="center", fontsize=11, color=SLATE, fontweight="bold")
    ax.text(4.45, 2.05, r"$b_m\frac{d^m x}{dt^m}+\cdots+b_0 x$", ha="center", va="center", fontsize=10, color=NAVY)
    ax.text(4.45, 1.45, "时域：求导难算", ha="center", va="center", fontsize=8.8, color=SLATE)

    draw_arrow(ax, 5.8, 2.8, 6.28, 2.8, color=PURPLE, lw=2.0, text="拉氏变换\nd/dt → s", text_offset=(0, 0.45), fontsize=8.2)

    # Stage 3: Rational function
    draw_box(ax, 6.32, 1.2, 2.45, 3.2, "", fc=PURPLE_BG, ec=PURPLE, lw=1.6)
    ax.text(7.55, 4.05, "③ 有理传递函数", ha="center", va="center", fontsize=10.5, color=PURPLE, fontweight="bold")
    ax.text(7.55, 2.8, r"$H(s)=\frac{b_m s^m+\cdots+b_0}{a_n s^n+\cdots+a_0}$", ha="center", va="center", fontsize=10.5, color=NAVY)
    ax.text(7.55, 1.75, "两个 s 的多项式之比\n（必为有理函数！）", ha="center", va="center", fontsize=8.8, color=PURPLE, linespacing=1.45)

    draw_arrow(ax, 8.82, 2.8, 9.25, 2.8, color=RED, lw=2.0, text="部分分式", text_offset=(0, 0.3), fontsize=8.5)

    # Stage 4: Pole-Residue
    draw_box(ax, 9.3, 1.2, 2.5, 3.2, "", fc=RED_BG, ec=RED, lw=1.8)
    ax.text(10.55, 4.05, "④ 极点-留数形式", ha="center", va="center", fontsize=10.5, color=RED, fontweight="bold")
    ax.text(10.55, 2.95, r"$H(s)=\sum_{k=1}^{N}\frac{c_k}{s-a_k}$", ha="center", va="center", fontsize=11.5, color=NAVY)
    ax.text(10.55, 2.25, r"$+\; d \;+\; s\cdot e$", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(10.55, 1.55, "每项 = 独立动态模式\n可直接画成 RL / RLC!", ha="center", va="center", fontsize=8.8, color=RED, fontweight="bold", linespacing=1.4)

    # Bottom takeaway strip
    ax.text(6.0, 0.48, "小结：使用有理函数并不是生硬套用，而是 LTI 电路的微分方程在 s 域天然对应有理函数形式。",
            ha="center", va="center", fontsize=10, color=NAVY, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.35", fc=AMBER_BG, ec=AMBER, lw=1.2))
    save_png(fig, "v2_02_lti_to_rational.png")


# ---------------------------------------------------------------------------
# 3. Vector Fitting Linearization & Pole Cancellation diagram
# ---------------------------------------------------------------------------
def make_vf_linearize():
    fig, ax = plt.subplots(figsize=(11.5, 5.0))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.4)
    ax.axis("off")

    # Top row: Stage 1 (Relocate poles) -> y in [3.15, 5.20]
    draw_box(ax, 0.2, 3.15, 2.8, 2.05, "", fc=BLUE_BG, ec=BLUE, lw=1.5, zorder=1)
    ax.text(1.6, 4.86, "Step 1：先猜一组极点", ha="center", va="center", fontsize=10, color=BLUE, fontweight="bold")
    ax.text(1.6, 4.20, r"$\tilde{a}_1, \tilde{a}_2, \dots, \tilde{a}_N$", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(1.6, 3.55, "构造辅助函数：\n" + r"$\sigma(s) = 1 + \sum \frac{\tilde{c}_k}{s-\tilde{a}_k}$",
            ha="center", va="center", fontsize=9, color=SLATE, linespacing=1.45)

    draw_arrow(ax, 3.05, 4.18, 3.55, 4.18, color=SLATE, lw=1.8)

    draw_box(ax, 3.6, 3.15, 4.2, 2.05, "", fc=PURPLE_BG, ec=PURPLE, lw=1.6, zorder=1)
    ax.text(5.7, 4.86, "Step 2：两边乘 σ(s) → 变成线性最小二乘！", ha="center", va="center", fontsize=9.8, color=PURPLE, fontweight="bold")
    ax.text(5.7, 4.12, r"$\sum \frac{c_k}{s-\tilde{a}_k} + d + se - \left(\sum \frac{\tilde{c}_k}{s-\tilde{a}_k}\right) H(s) = H(s)$",
            ha="center", va="center", fontsize=9.4, color=NAVY)
    ax.text(5.7, 3.45, r"极点 $\tilde{a}$ 已知 → 未知数 $(c, d, e, \tilde{c})$ 全在分子 → 解 $Ax=b$",
            ha="center", va="center", fontsize=8.2, color=PURPLE, fontweight="bold")

    draw_arrow(ax, 7.85, 4.18, 8.35, 4.18, color=SLATE, lw=1.8)

    draw_box(ax, 8.4, 3.15, 3.4, 2.05, "", fc=RED_BG, ec=RED, lw=1.7, zorder=1)
    ax.text(10.1, 4.86, "Step 3：相除消去猜想极点！", ha="center", va="center", fontsize=10, color=RED, fontweight="bold")
    ax.text(10.1, 4.10, r"$H(s) = \frac{(\sigma H)_{\mathrm{fit}}(s)}{\sigma(s)} = e\frac{\prod(s-z_k)}{\prod(s-\tilde{z}_k)}$",
            ha="center", va="center", fontsize=10.0, color=NAVY)
    ax.text(10.1, 3.44, r"分母 $\prod(s-\tilde{a}_k)$ 完美约掉！" + "\n" + r"$\sigma(s)$ 的零点 $\tilde{z}$ = 新极点", ha="center", va="center", fontsize=8.5, color=RED, fontweight="bold")

    # Down arrow from Step 3 to Step 4
    draw_arrow(ax, 10.1, 3.10, 10.1, 2.15, color=RED, lw=1.9)

    # Bottom row -> y in [0.22, 2.08] (clean 1.07-unit middle corridor for loop-back arrow!)
    draw_box(ax, 7.55, 0.22, 4.25, 1.86, "", fc=AMBER_BG, ec=AMBER, lw=1.6, zorder=1)
    ax.text(9.68, 1.76, "Step 4：求特征值 + 稳定翻转", ha="center", va="center", fontsize=10, color=AMBER, fontweight="bold")
    ax.text(9.68, 1.16, r"$a^{\mathrm{new}} = \mathrm{eig}(A - b\tilde{c}^T)$", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(9.68, 0.56, r"若 $\mathrm{Re}(a) > 0$ → 实部取反翻回左半平面" + "\n" + r"用新极点替换 $\tilde{a}$，循环迭代至收敛", ha="center", va="center", fontsize=8.4, color=SLATE)

    # Clean orthogonal-like loop-back through middle corridor y=2.62 (zero box overlap!)
    ax.plot([8.2, 8.2, 1.6], [2.10, 2.62, 2.62], color=AMBER, lw=2.0, zorder=5)
    draw_arrow(ax, 1.6, 2.62, 1.6, 3.12, color=AMBER, lw=2.0)
    ax.text(4.9, 2.62, "极点未收敛？用新极点替换 ã，继续迭代（通常 3~6 轮）",
            ha="center", va="center", fontsize=8.8, color=AMBER, fontweight="bold",
            bbox=dict(boxstyle="round,pad=0.22", fc=AMBER_BG, ec=AMBER, lw=1.0), zorder=6)

    # Stage 2 box
    draw_box(ax, 0.2, 0.22, 5.5, 1.86, "", fc=GREEN_BG, ec=GREEN, lw=1.8, zorder=1)
    ax.text(2.95, 1.76, "第二阶段（极点收敛后）：固定极点，直接求留数", ha="center", va="center", fontsize=10, color=GREEN, fontweight="bold")
    ax.text(2.95, 1.14, r"$\sum_{k=1}^N \frac{c_k}{s_i - a_k} + d + s_i e \approx H(s_i)$", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(2.95, 0.54, r"最后解一次线性最小二乘 → 输出最终 $(a_k, c_k, d, e)$！", ha="center", va="center", fontsize=8.8, color=GREEN, fontweight="bold")

    draw_arrow(ax, 7.50, 1.15, 5.75, 1.15, color=GREEN, lw=2.0, text="收敛！", text_offset=(0, 0.26), fontsize=9)
    save_png(fig, "v2_03_vf_linearize.png")


# ---------------------------------------------------------------------------
# 4. 884.pdf Fig. 1: 2-Port Pi-Network + Eq. (1)-(3)
# ---------------------------------------------------------------------------
def make_884_pi2port():
    fig, ax = plt.subplots(figsize=(11.2, 4.6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 4.8)
    ax.axis("off")

    # Left half: Circuit schematic of Fig. 1
    ax.text(3.1, 4.45, "二端口 Π 型等效电路（孔繁等, 2013 图 1）", ha="center", va="center", fontsize=10.8, color=NAVY, fontweight="bold")
    # Port 1 wire & Port 2 wire
    ax.plot([0.8, 1.9], [3.2, 3.2], color=NAVY, lw=2.0)
    ax.plot([4.3, 5.4], [3.2, 3.2], color=NAVY, lw=2.0)
    # Ground bus
    ax.plot([0.8, 5.4], [0.9, 0.9], color=NAVY, lw=2.0)
    draw_ground(ax, 3.1, 0.9, scale=0.85)

    # Port terminals
    draw_node(ax, 0.8, 3.2, filled=False, r=0.08)
    draw_node(ax, 0.8, 0.9, filled=False, r=0.08)
    draw_node(ax, 5.4, 3.2, filled=False, r=0.08)
    draw_node(ax, 5.4, 0.9, filled=False, r=0.08)

    # Junction nodes
    draw_node(ax, 1.9, 3.2, filled=True, r=0.07)
    draw_node(ax, 4.3, 3.2, filled=True, r=0.07)
    draw_node(ax, 1.9, 0.9, filled=True, r=0.07)
    draw_node(ax, 4.3, 0.9, filled=True, r=0.07)

    # Branch YB (top series)
    draw_box(ax, 2.35, 2.88, 1.5, 0.64, r"$Y_B$", fc=RED_BG, ec=RED, tc=RED, fontsize=12, bold=True, lw=1.8)
    ax.plot([1.9, 2.35], [3.2, 3.2], color=NAVY, lw=2.0)
    ax.plot([3.85, 4.3], [3.2, 3.2], color=NAVY, lw=2.0)

    # Branch YA (left shunt)
    draw_box(ax, 1.52, 1.55, 0.76, 1.0, r"$Y_A$", fc=BLUE_BG, ec=BLUE, tc=BLUE, fontsize=12, bold=True, lw=1.8)
    ax.plot([1.9, 1.9], [3.2, 2.55], color=NAVY, lw=2.0)
    ax.plot([1.9, 1.9], [1.55, 0.9], color=NAVY, lw=2.0)

    # Branch YC (right shunt)
    draw_box(ax, 3.92, 1.55, 0.76, 1.0, r"$Y_C$", fc=GREEN_BG, ec=GREEN, tc=GREEN, fontsize=12, bold=True, lw=1.8)
    ax.plot([4.3, 4.3], [3.2, 2.55], color=NAVY, lw=2.0)
    ax.plot([4.3, 4.3], [1.55, 0.9], color=NAVY, lw=2.0)

    # Current arrows & Voltage labels
    draw_arrow(ax, 0.95, 3.55, 1.65, 3.55, color=BLUE, lw=1.8, text=r"$I_1$", text_offset=(0, 0.28), fontsize=11)
    draw_arrow(ax, 5.25, 3.55, 4.55, 3.55, color=GREEN, lw=1.8, text=r"$I_2$", text_offset=(0, 0.28), fontsize=11)
    ax.text(0.55, 2.05, r"$U_1$", ha="center", va="center", fontsize=12, color=NAVY, fontweight="bold")
    ax.text(0.8, 2.85, "+", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(0.8, 1.25, "−", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(5.65, 2.05, r"$U_2$", ha="center", va="center", fontsize=12, color=NAVY, fontweight="bold")
    ax.text(5.4, 2.85, "+", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(5.4, 1.25, "−", ha="center", va="center", fontsize=11, color=NAVY)

    # Right half: Derivation cards (Eq. 1 -> Eq. 2 -> Eq. 3)
    draw_box(ax, 6.3, 3.35, 5.4, 1.15, "", fc=CARD, ec=BORDER, lw=1.3)
    ax.text(6.55, 4.2, "式 (1) 二端口 Y 参数定义：", ha="left", va="center", fontsize=9.8, color=SLATE, fontweight="bold")
    ax.text(9.0, 3.68, r"$I_1 = Y_{11}U_1 + Y_{12}U_2,\qquad I_2 = Y_{21}U_1 + Y_{22}U_2$",
            ha="center", va="center", fontsize=10.5, color=NAVY)

    draw_box(ax, 6.3, 1.95, 5.4, 1.2, "", fc=CARD, ec=BORDER, lw=1.3)
    ax.text(6.55, 2.88, "式 (2) 按图 1 列 KCL 方程：", ha="left", va="center", fontsize=9.8, color=SLATE, fontweight="bold")
    ax.text(9.0, 2.35, r"$I_1 = (Y_A+Y_B)U_1 - Y_B U_2,\quad I_2 = -Y_B U_1 + (Y_B+Y_C)U_2$",
            ha="center", va="center", fontsize=9.8, color=NAVY)

    draw_box(ax, 6.3, 0.3, 5.4, 1.4, "", fc=RED_BG, ec=RED, lw=1.8)
    ax.text(6.55, 1.42, r"式 (3) 对照系数（互易网络 $Y_{12} = Y_{21}$）：", ha="left", va="center", fontsize=10, color=RED, fontweight="bold")
    ax.text(9.0, 0.78, r"$Y_A = Y_{11}+Y_{12}, \quad Y_C = Y_{22}+Y_{12}, \quad Y_B = -Y_{12}$",
            ha="center", va="center", fontsize=11.5, color=NAVY, fontweight="bold")

    draw_arrow(ax, 9.0, 3.32, 9.0, 3.18, color=SLATE, lw=1.4)
    draw_arrow(ax, 9.0, 1.92, 9.0, 1.73, color=RED, lw=1.6)
    save_png(fig, "v2_04_884_pi2port.png")


# ---------------------------------------------------------------------------
# 5. 884.pdf Fig. 3 (Real pole -> RL) & Fig. 4 (Complex pair -> R1-L1-(R2||C1))
# ---------------------------------------------------------------------------
def make_884_rl_rlc():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.7), gridspec_kw={"width_ratios": [1.0, 1.35]})
    for ax in (ax1, ax2):
        ax.axis("off")

    # Left: Fig. 3 Real pole -> series R-L
    ax1.set_xlim(0, 5.2)
    ax1.set_ylim(0, 5.1)
    draw_box(ax1, 0.1, 0.15, 5.0, 4.8, "", fc=BLUE_BG, ec=BLUE, lw=1.6, zorder=1)
    ax1.text(2.6, 4.62, "实极点 → R-L 串联支路（文献图 3）", ha="center", va="center", fontsize=11, color=BLUE, fontweight="bold", zorder=5)
    ax1.text(2.6, 4.0, r"$Y_r(s) = \frac{c_k}{s - a_k} = \frac{1}{\frac{s}{c_k} - \frac{a_k}{c_k}} = \frac{1}{R + s L}$",
             ha="center", va="center", fontsize=11.5, color=NAVY, zorder=5)

    # Schematic R - L
    draw_node(ax1, 0.65, 2.75, filled=False, r=0.09)
    draw_node(ax1, 4.55, 2.75, filled=False, r=0.09)
    draw_resistor_h(ax1, 0.74, 2.6, 2.75, "R", color=BLUE, lw=2.0, dy=0.16, label_dy=0.25, fontsize=11)
    draw_inductor_h(ax1, 2.6, 4.46, 2.75, "L", color=BLUE, lw=2.0, r=0.14, n_loops=4, label_dy=0.25, fontsize=11)

    # Formula box Eq. (10)
    draw_box(ax1, 0.45, 0.42, 4.3, 1.38, "", fc=BG, ec=BLUE, lw=1.4, zorder=2)
    ax1.text(2.6, 1.50, "式 (10) 元件计算公式：", ha="center", va="center", fontsize=9.8, color=SLATE, fontweight="bold", zorder=5)
    ax1.text(2.6, 0.90, r"$L = \frac{1}{c_k}, \qquad R = -\frac{a_k}{c_k}$", ha="center", va="center", fontsize=13, color=NAVY, zorder=5)

    # Right: Fig. 4 Complex conjugate pair -> R1-L1-(R2||C1)
    ax2.set_xlim(0, 7.0)
    ax2.set_ylim(0, 5.1)
    draw_box(ax2, 0.1, 0.15, 6.8, 4.8, "", fc=RED_BG, ec=RED, lw=1.6, zorder=1)
    ax2.text(3.5, 4.62, "共轭复极点对 → 四元件 RLC 支路（文献图 4）", ha="center", va="center", fontsize=11, color=RED, fontweight="bold", zorder=5)
    ax2.text(3.5, 4.02, r"$Y_{\mathrm{RLC}}(s) = \frac{c_1}{s-a_1} + \frac{c_2}{s-a_2} = \frac{1}{R_1 + s L_1 + \frac{R_2}{1 + s R_2 C_1}}$",
             ha="center", va="center", fontsize=10.8, color=NAVY, zorder=5)

    # Schematic R1 - L1 - (R2 || C1)
    y0 = 2.82
    draw_node(ax2, 0.55, y0, filled=False, r=0.09)
    draw_resistor_h(ax2, 0.64, 2.15, y0, r"$R_1$", color=RED, lw=2.0, dy=0.14, label_dy=0.22, fontsize=10.5)
    draw_inductor_h(ax2, 2.15, 3.75, y0, r"$L_1$", color=RED, lw=2.0, r=0.13, n_loops=4, label_dy=0.22, fontsize=10.5)
    draw_node(ax2, 3.95, y0, filled=True, r=0.07)
    ax2.plot([3.75, 3.95], [y0, y0], color=RED, lw=2.0, zorder=4)
    # Parallel fork (zorder=4 so visible above background box!)
    ax2.plot([3.95, 3.95], [y0 - 0.44, y0 + 0.44], color=RED, lw=2.0, zorder=4)
    ax2.plot([5.95, 5.95], [y0 - 0.44, y0 + 0.44], color=RED, lw=2.0, zorder=4)
    draw_resistor_h(ax2, 3.95, 5.95, y0 + 0.44, r"$R_2$", color=RED, lw=2.0, dy=0.12, label_dy=0.16, fontsize=10.5)
    draw_capacitor_h(ax2, 3.95, 5.95, y0 - 0.44, r"$C_1$", color=RED, lw=2.0, gap=0.11, plate=0.20, label_dy=-0.24, fontsize=10.5)
    draw_node(ax2, 5.95, y0, filled=True, r=0.07)
    ax2.plot([5.95, 6.4], [y0, y0], color=RED, lw=2.0, zorder=4)
    draw_node(ax2, 6.45, y0, filled=False, r=0.09)

    # Formula box Eq. (13)
    draw_box(ax2, 0.4, 0.35, 6.2, 1.40, "", fc=BG, ec=RED, lw=1.4, zorder=2)
    ax2.text(3.5, 1.50, "式 (13) 精确解析解（4 个实参数一一对应 4 个元件，无近似）：", ha="center", va="center", fontsize=9.3, color=SLATE, fontweight="bold", zorder=5)
    ax2.text(3.5, 1.05, r"$k = \frac{c_1 a_2 + c_2 a_1}{c_1+c_2}, \quad L_1 = \frac{1}{c_1+c_2}, \quad R_1 = \frac{k-(a_1+a_2)}{c_1+c_2}$",
             ha="center", va="center", fontsize=10.2, color=NAVY, zorder=5)
    ax2.text(3.5, 0.58, r"$C_1 = \frac{c_1+c_2}{a_1 a_2 + [k-(a_1+a_2)]k}, \qquad R_2 = \frac{-1}{C_1 \cdot k}$",
             ha="center", va="center", fontsize=10.2, color=NAVY, zorder=5)

    plt.tight_layout(w_pad=0.8)
    save_png(fig, "v2_05_884_rl_rlc.png")


# ---------------------------------------------------------------------------
# 6. 884.pdf Fig. 2: 4-Port Differential Via Network (10 branches)
# ---------------------------------------------------------------------------
def make_884_diff4port():
    fig, ax = plt.subplots(figsize=(11.5, 4.8))
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 5.0)
    ax.axis("off")

    # Left: 4-port fully connected network (Fig. 2 redrawn cleanly)
    ax.text(3.3, 4.68, "884.pdf 图 2：差分对过孔四端口等效电路（10 条支路）", ha="center", va="center", fontsize=11, color=NAVY, fontweight="bold")

    # 4 port coordinates: P1 (bottom-left), P2 (bottom-right), P3 (top-left), P4 (top-right)
    pts = {
        1: (1.1, 1.35),
        2: (5.5, 1.35),
        3: (1.6, 3.85),
        4: (5.0, 3.85),
    }

    # Helper to draw labeled admittance block along segment
    def branch_seg(pA, pB, label, color, bg, offset_frac=0.5, rad=0.0):
        x1, y1 = pA
        x2, y2 = pB
        ax.plot([x1, x2], [y1, y2], color=color, lw=2.0, zorder=2)
        mx = x1 + (x2 - x1) * offset_frac
        my = y1 + (y2 - y1) * offset_frac
        ax.text(mx, my, label, ha="center", va="center", fontsize=9.5, color=color, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.22", fc=bg, ec=color, lw=1.3), zorder=5)

    # Through paths (via 1: P1-P3 -> YE; via 2: P2-P4 -> YG)
    branch_seg(pts[1], pts[3], r"$Y_E$ (-Y₁₃)", RED, RED_BG, 0.5)
    branch_seg(pts[2], pts[4], r"$Y_G$ (-Y₂₄)", RED, RED_BG, 0.5)
    # Wait: let's match 884.pdf Fig. 2 & Eq. (6) EXACTLY!
    # Check 884.pdf Eq. (6):
    # YE = -Y12, YF = -Y24? Wait let's check our PDF read of p.871 Eq. (6)!
    # In p.871 Eq. (6):
    # YE = -Y12 = -Y21
    # YF = -Y24 = -Y42? Wait let's look closely at p.871 Fig. 2 & Eq. (6)!
    # In Fig. 2: U1 (left-bottom), U3 (top-left), U4 (top-right), U2 (right-bottom)
    # Between U1 and U3 is YE? Wait Eq. (5) says:
    # I1 = (YA+YE+YI+YH)U1 + (-YE)U2 + (-YH)U3 + (-YI)U4!
    # Look at Eq. (6) in 884.pdf:
    # YE = -Y12, YF = -Y24, YG = -Y34, YH = -Y13, YI = -Y14, YJ = -Y23!!
    # So: P1-P2 = YE, P1-P3 = YH, P1-P4 = YI, P2-P3 = YJ, P2-P4 = YF, P3-P4 = YG!
    # Let's redraw cleanly with EXACT Eq. (6) indices!
    ax.cla()
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 5.0)
    ax.axis("off")
    ax.text(3.3, 4.72, "差分对过孔四端口等效拓扑（孔繁等, 2013 图 2 / 式 6）", ha="center", va="center", fontsize=10.6, color=NAVY, fontweight="bold")

    # Place P1(top-left), P3(top-right) = Trace 1 (through YH)
    # Place P2(bottom-left), P4(bottom-right) = Trace 2 (through YF)
    # This makes the differential pair geometry (two parallel traces 1->3 and 2->4!) crystal clear!
    P1 = (1.1, 3.65)
    P3 = (5.4, 3.65)
    P2 = (1.1, 1.45)
    P4 = (5.4, 1.45)

    # Diagonal cross-coupling (FEXT): YI (1-4) and YJ (2-3)
    branch_seg(P1, P4, r"$Y_I$", PURPLE, PURPLE_BG, 0.30)
    branch_seg(P2, P3, r"$Y_J$", PURPLE, PURPLE_BG, 0.30)
    # Through paths (Via 1: 1-3 = YH; Via 2: 2-4 = YF)
    branch_seg(P1, P3, r"$Y_H$ (走线1直通)", RED, RED_BG, 0.5)
    branch_seg(P2, P4, r"$Y_F$ (走线2直通)", RED, RED_BG, 0.5)
    # Near-end & far-end coupling: YE (1-2) and YG (3-4)
    branch_seg(P1, P2, r"$Y_E$", AMBER, AMBER_BG, 0.5)
    branch_seg(P3, P4, r"$Y_G$", AMBER, AMBER_BG, 0.5)

    # Shunt branches to ground: YA (P1), YB (P2), YC (P3), YD (P4)
    shunts = [
        (P1, (-0.55, 0.45), r"$Y_A$", "Port 1"),
        (P2, (-0.55, -0.55), r"$Y_B$", "Port 2"),
        (P3, (0.55, 0.45), r"$Y_C$", "Port 3"),
        (P4, (0.55, -0.55), r"$Y_D$", "Port 4"),
    ]
    for (px, py), (dx, dy), lbl, pname in shunts:
        gx, gy = px + dx, py + dy
        ax.plot([px, gx], [py, gy], color=BLUE, lw=1.7, zorder=2)
        ax.text(gx, gy, lbl, ha="center", va="center", fontsize=9.2, color=BLUE, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.2", fc=BLUE_BG, ec=BLUE, lw=1.2), zorder=5)
        draw_ground(ax, gx, gy - 0.23, color=BLUE, lw=1.2, scale=0.6)
        draw_node(ax, px, py, color=NAVY, r=0.11, filled=True)
        # Port label
        off_y = 0.28 if py > 2.5 else -0.30
        ax.text(px, py + off_y, pname, ha="center", va="center", fontsize=9.5, color=NAVY, fontweight="bold")

    # Legend below left diagram
    ax.text(3.25, 0.18, "红：直通支路   橙：近/远端耦合   紫：交叉互耦   蓝：对地寄生导纳",
            ha="center", va="center", fontsize=8.8, color=SLATE)

    # Right half: Exact Eq. (6) mapping table
    draw_box(ax, 6.55, 2.55, 5.45, 2.05, "", fc=BLUE_BG, ec=BLUE, lw=1.5)
    ax.text(6.8, 4.32, "4 条对地支路（每端口总对地导纳）：", ha="left", va="center", fontsize=9.8, color=BLUE, fontweight="bold")
    eq_shunt = (
        r"$Y_A = Y_{11} + Y_{12} + Y_{13} + Y_{14}$" + "\n" +
        r"$Y_B = Y_{21} + Y_{22} + Y_{23} + Y_{24}$" + "\n" +
        r"$Y_C = Y_{31} + Y_{32} + Y_{33} + Y_{34}$" + "\n" +
        r"$Y_D = Y_{41} + Y_{42} + Y_{43} + Y_{44}$"
    )
    ax.text(9.25, 3.35, eq_shunt, ha="center", va="center", fontsize=10, color=NAVY, linespacing=1.45)

    draw_box(ax, 6.55, 0.35, 5.45, 2.0, "", fc=RED_BG, ec=RED, lw=1.5)
    ax.text(6.8, 2.08, r"6 条端口间互耦支路（互易 $Y_{ij} = Y_{ji}$）：", ha="left", va="center", fontsize=9.8, color=RED, fontweight="bold")
    eq_coup = (
        r"$Y_E = -Y_{12}$ (近端)        $Y_G = -Y_{34}$ (远端)" + "\n" +
        r"$Y_H = -Y_{13}$ (直通1)      $Y_F = -Y_{24}$ (直通2)" + "\n" +
        r"$Y_I = -Y_{14}$ (交叉1)      $Y_J = -Y_{23}$ (交叉2)"
    )
    ax.text(9.25, 1.15, eq_coup, ha="center", va="center", fontsize=9.6, color=NAVY, linespacing=1.55)

    save_png(fig, "v2_06_884_diff4port.png")


# ---------------------------------------------------------------------------
# 7. Murata Capacitor data + 884.pdf Eq. (3) verification
# ---------------------------------------------------------------------------
def make_cap_data_y(arr, res):
    f = arr["f"]
    S = arr["S_data"]
    YA, YB, YC = arr["YA"], arr["YB"], arr["YC"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.3))

    # Left: S11 and S21
    ax1.semilogx(f, 20 * np.log10(np.abs(S[:, 1, 0])), color=RED, lw=2.0, label=r"$|S_{21}|$ (插入损耗)")
    ax1.semilogx(f, 20 * np.log10(np.abs(S[:, 0, 0])), color=BLUE, lw=2.0, label=r"$|S_{11}|$ (回波损耗)")
    ax1.axvline(res["srf_data_hz"], color=SLATE, ls="--", lw=1.1, alpha=0.8)
    ax1.text(res["srf_data_hz"] * 1.18, -55, f"自谐振 SRF\n{res['srf_data_hz']/1e6:.2f} MHz", fontsize=8.8, color=SLATE)
    ax1.set_title("a) Murata GRM155R71C104KA88 原始 S 参数", fontsize=10.5, fontweight="bold", loc="left", color=NAVY)
    ax1.set_xlabel("频率 [Hz]")
    ax1.set_ylabel("幅度 [dB]")
    ax1.set_ylim(-68, 5)
    ax1.legend(loc="lower right", fontsize=9)

    # Right: |YA|, |YC| vs |YB|
    ax2.loglog(f, np.abs(YB), color=RED, lw=2.2, label=r"$|Y_B| = |-Y_{12}|$ (串联支路)")
    ax2.loglog(f, np.maximum(np.abs(YA), 1e-18), color=BLUE, lw=1.4, ls="--", label=r"$|Y_A| = |Y_{11}+Y_{12}| \sim 10^{-16}$")
    ax2.loglog(f, np.maximum(np.abs(YC), 1e-18), color=GREEN, lw=1.4, ls=":", label=r"$|Y_C| = |Y_{22}+Y_{12}| \sim 10^{-15}$")
    ax2.axhspan(1e-18, 1e-12, color=BLUE_BG, alpha=0.6)
    ax2.text(2e3, 1e-14, "浮点舍入零值 → 对地支路开路！\n只需拟合 Y_B 一条支路", fontsize=9.2, color=BLUE, fontweight="bold")
    ax2.set_title("b) 代入 Π 型支路公式 (3)：对地支路近乎为零", fontsize=10.5, fontweight="bold", loc="left", color=NAVY)
    ax2.set_xlabel("频率 [Hz]")
    ax2.set_ylabel("支路导纳幅值 |Y| [S]")
    ax2.set_ylim(1e-18, 2e2)
    ax2.legend(loc="center right", fontsize=8.6)

    plt.tight_layout(w_pad=1.5)
    save_png(fig, "v2_07_cap_data_y.png")


# ---------------------------------------------------------------------------
# 8. skrf.VectorFitting on YB + order sweep
# ---------------------------------------------------------------------------
def make_cap_vf_fit(arr, res):
    f = arr["f"]
    YB = arr["YB"]
    Y_vf = arr["Y_vf"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.3))

    # Left: |YB| and Re/Im match
    ax1.loglog(f, np.abs(YB), color=NAVY, lw=2.6, label="原始 |Y_B| (s2p)")
    ax1.loglog(f, np.abs(Y_vf), color=RED, lw=1.6, ls="--", label="16 阶 VF 拟合 |Y_B|")
    ax1.loglog(f, np.abs(YB.real), color=BLUE, lw=1.5, alpha=0.75, label="原始 Re(Y_B)")
    ax1.loglog(f, np.abs(Y_vf.real), color=AMBER, lw=1.3, ls=":", label="拟合 Re(Y_B)")
    ax1.set_title(f"a) Y_B(s) 矢量拟合结果（相对 RMS = {res['y_rel_rms']:.2e}）", fontsize=10.2, fontweight="bold", loc="left", color=NAVY)
    ax1.set_xlabel("频率 [Hz]")
    ax1.set_ylabel("导纳 [S]")
    ax1.legend(loc="lower right", fontsize=8.5)

    # Right: Order sweep
    sw = res["order_sweep"]
    ords = [r["order"] for r in sw]
    y_rms = [r["y_rel_rms"] for r in sw]
    s21_db = [r["dS21_db_rms"] for r in sw]

    ax2.semilogy(ords, y_rms, "o-", color=BLUE, lw=2.2, ms=6.5, label="导纳相对 RMS")
    ax2.semilogy(ords, s21_db, "s--", color=RED, lw=2.0, ms=6.0, label=r"$|\Delta S_{21}|$ RMS [dB]")
    ax2.scatter([16], [y_rms[-1]], s=130, facecolors="none", edgecolors=GREEN, lw=2.2, zorder=6)
    ax2.annotate("选定 16 阶\n8 实极点 + 4 共轭对\nY_rms = 3.9e-10",
                 xy=(16, y_rms[-1]), xytext=(11.0, 2e-9),
                 arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.5),
                 fontsize=8.8, color=GREEN, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc=GREEN_BG, ec=GREEN, lw=1.0))
    ax2.set_title("b) 拟合阶数 vs 误差收敛曲线", fontsize=10.2, fontweight="bold", loc="left", color=NAVY)
    ax2.set_xlabel("模型总阶数 N（极点个数）")
    ax2.set_ylabel("误差指标")
    ax2.set_xticks(ords)
    ax2.legend(loc="upper right", fontsize=8.8)

    plt.tight_layout(w_pad=1.5)
    save_png(fig, "v2_08_cap_vf_fit.png")


# ---------------------------------------------------------------------------
# 9. Circuit Topology Comparison: Our 884.pdf Parallel vs Murata Official Series
# ---------------------------------------------------------------------------
def make_cap_circuit_cmp(res):
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.8), gridspec_kw={"width_ratios": [1.05, 1.0]})
    for ax in (ax1, ax2):
        ax.axis("off")

    # LEFT: Our 884.pdf Parallel Admittance Topology (12 branches)
    ax1.set_xlim(0, 6.2)
    ax1.set_ylim(0, 5.4)
    draw_box(ax1, 0.1, 0.12, 6.0, 5.15, "", fc=RED_BG, ec=RED, lw=1.6, zorder=1)
    ax1.text(3.1, 4.96, "VF 导纳综合电路（并联导纳型，文献图 5 结构）", ha="center", va="center", fontsize=10.5, color=RED, fontweight="bold", zorder=5)
    ax1.text(3.1, 4.60, "12 条并联支路 = 8×RL + 4×RLC（共 32 个元件）", ha="center", va="center", fontsize=9.0, color=SLATE, zorder=5)

    xL, xR = 0.78, 5.42
    ax1.plot([xL, xL], [1.42, 4.02], color=NAVY, lw=2.2, zorder=4)
    ax1.plot([xR, xR], [1.42, 4.02], color=NAVY, lw=2.2, zorder=4)
    ax1.plot([0.30, xL], [2.72, 2.72], color=NAVY, lw=2.2, zorder=4)
    ax1.plot([xR, 5.90], [2.72, 2.72], color=NAVY, lw=2.2, zorder=4)
    draw_node(ax1, 0.30, 2.72, filled=False, r=0.08)
    draw_node(ax1, 5.90, 2.72, filled=False, r=0.08)
    ax1.text(0.34, 3.04, "P1", ha="center", va="center", fontsize=9.5, color=NAVY, fontweight="bold", zorder=5)
    ax1.text(5.86, 3.04, "P2", ha="center", va="center", fontsize=9.5, color=NAVY, fontweight="bold", zorder=5)

    # Branch 1 (top): RL7 (positive real pole)
    y1 = 4.02
    draw_node(ax1, xL, y1, color=NAVY, r=0.06)
    draw_node(ax1, xR, y1, color=NAVY, r=0.06)
    draw_resistor_h(ax1, xL, 3.05, y1, "0.996 Ω", color=BLUE, lw=1.6, dy=0.11, label_dy=0.15, fontsize=8.2)
    draw_inductor_h(ax1, 3.05, xR, y1, "0.908 nH", color=BLUE, lw=1.6, r=0.09, n_loops=4, label_dy=0.15, fontsize=8.2)
    ax1.text(3.1, 3.60, "… 共 8 条实极点 R-L 支路（式 10）…", ha="center", va="center", fontsize=8.5, color=BLUE, style="italic", zorder=5)

    # Branch 2 (middle): RLC1 (26.5 MHz main self-resonance!)
    y2 = 2.82
    draw_node(ax1, xL, y2, color=NAVY, r=0.06)
    draw_node(ax1, xR, y2, color=NAVY, r=0.06)
    draw_resistor_h(ax1, xL, 2.02, y2, "26mΩ", color=RED, lw=1.7, dy=0.11, label_dy=0.15, fontsize=8.0)
    draw_inductor_h(ax1, 2.02, 3.25, y2, "0.40nH", color=RED, lw=1.7, r=0.09, n_loops=3, label_dy=0.15, fontsize=8.0)
    ax1.plot([3.25, 3.45], [y2, y2], color=RED, lw=1.7, zorder=4)
    ax1.plot([3.45, 3.45], [y2 - 0.30, y2 + 0.30], color=RED, lw=1.7, zorder=4)
    ax1.plot([5.15, 5.15], [y2 - 0.30, y2 + 0.30], color=RED, lw=1.7, zorder=4)
    draw_resistor_h(ax1, 3.45, 5.15, y2 + 0.30, "-0.98Ω", color=RED, lw=1.6, dy=0.09, label_dy=0.13, fontsize=7.8)
    draw_capacitor_h(ax1, 3.45, 5.15, y2 - 0.30, "85.8nF", color=RED, lw=1.6, gap=0.08, plate=0.14, label_dy=-0.20, fontsize=7.8)
    ax1.plot([5.15, xR], [y2, y2], color=RED, lw=1.7, zorder=4)
    ax1.text(1.0, 2.34, "↑ 主谐振 RLC1 (26.5 MHz)", ha="left", va="center", fontsize=8.2, color=RED, fontweight="bold", zorder=5)

    # Branch 3 (bottom): RLC2 (55.6 MHz, all positive)
    y3 = 1.42
    draw_node(ax1, xL, y3, color=NAVY, r=0.06)
    draw_node(ax1, xR, y3, color=NAVY, r=0.06)
    draw_resistor_h(ax1, xL, 2.02, y3, "0.51Ω", color=NAVY, lw=1.5, dy=0.10, label_dy=0.14, fontsize=8.0)
    draw_inductor_h(ax1, 2.02, 3.25, y3, "4.21nH", color=NAVY, lw=1.5, r=0.09, n_loops=3, label_dy=0.14, fontsize=8.0)
    ax1.plot([3.25, 3.45], [y3, y3], color=NAVY, lw=1.5, zorder=4)
    ax1.plot([3.45, 3.45], [y3 - 0.28, y3 + 0.28], color=NAVY, lw=1.5, zorder=4)
    ax1.plot([5.15, 5.15], [y3 - 0.28, y3 + 0.28], color=NAVY, lw=1.5, zorder=4)
    draw_resistor_h(ax1, 3.45, 5.15, y3 + 0.28, "13.6Ω", color=NAVY, lw=1.5, dy=0.08, label_dy=0.12, fontsize=7.8)
    draw_capacitor_h(ax1, 3.45, 5.15, y3 - 0.28, "1.92nF", color=NAVY, lw=1.5, gap=0.08, plate=0.13, label_dy=-0.18, fontsize=7.8)
    ax1.plot([5.15, xR], [y3, y3], color=NAVY, lw=1.5, zorder=4)
    ax1.text(3.1, 0.45, "特点：全部支路并联；允许局部负 R/L，总网络 100% 无源", ha="center", va="center", fontsize=8.6, color=RED, fontweight="bold", zorder=5)

    # RIGHT: Murata Official .mod Series Impedance Chain (15 stages)
    ax2.set_xlim(0, 6.2)
    ax2.set_ylim(0, 5.4)
    draw_box(ax2, 0.1, 0.12, 6.0, 5.15, "", fc=BLUE_BG, ec=BLUE, lw=1.6, zorder=1)
    ax2.text(3.1, 4.96, "Murata 官方 .mod（物理串联阻抗链）", ha="center", va="center", fontsize=10.8, color=BLUE, fontweight="bold", zorder=5)
    ax2.text(3.1, 4.60, "15 级串联支路（共 31 个元件，全部 R, L, C > 0）", ha="center", va="center", fontsize=9.0, color=SLATE, zorder=5)

    # Row 1: P1 -> (C1 || R100) -> L2 -> R3 ->
    yr1 = 3.55
    draw_node(ax2, 0.35, yr1, filled=False, r=0.08)
    ax2.text(0.35, yr1 + 0.34, "P1", ha="center", va="center", fontsize=9.5, color=NAVY, fontweight="bold", zorder=5)
    ax2.plot([0.43, 0.72], [yr1, yr1], color=NAVY, lw=1.8, zorder=4)
    # C1 || R100
    ax2.plot([0.72, 0.72], [yr1 - 0.32, yr1 + 0.32], color=BLUE, lw=1.7, zorder=4)
    ax2.plot([2.02, 2.02], [yr1 - 0.32, yr1 + 0.32], color=BLUE, lw=1.7, zorder=4)
    draw_capacitor_h(ax2, 0.72, 2.02, yr1 + 0.32, "C1=97.3nF", color=BLUE, lw=1.7, gap=0.08, plate=0.14, label_dy=0.17, fontsize=8.0)
    draw_resistor_h(ax2, 0.72, 2.02, yr1 - 0.32, "R100=5GΩ", color=SLATE, lw=1.4, dy=0.08, label_dy=-0.22, fontsize=7.5)
    # L2 & R3
    draw_inductor_h(ax2, 2.02, 3.68, yr1, "L2=190pH", color=BLUE, lw=1.7, r=0.09, n_loops=4, label_dy=0.20, fontsize=8.2)
    draw_resistor_h(ax2, 3.68, 5.28, yr1, "R3=15.8mΩ", color=BLUE, lw=1.7, dy=0.11, label_dy=0.20, fontsize=8.2)
    ax2.plot([5.28, 5.75, 5.75], [yr1, yr1, 1.85], color=NAVY, lw=1.8, zorder=4)

    # Row 2 (chained below, right-to-left)
    yr2 = 1.85
    ax2.plot([5.75, 5.45], [yr2, yr2], color=NAVY, lw=1.8, zorder=4)
    draw_box(ax2, 3.80, yr2 - 0.42, 1.65, 0.84, "7 级 R||C\n(介质损耗)", fc=BG, ec=BLUE, tc=NAVY, fontsize=8.5, lw=1.5, zorder=3)
    ax2.plot([3.48, 3.80], [yr2, yr2], color=NAVY, lw=1.8, zorder=4)
    draw_box(ax2, 2.15, yr2 - 0.42, 1.33, 0.84, "2 级 R||L\n(趋肤效应)", fc=BG, ec=BLUE, tc=NAVY, fontsize=8.5, lw=1.5, zorder=3)
    ax2.plot([1.83, 2.15], [yr2, yr2], color=NAVY, lw=1.8, zorder=4)
    draw_box(ax2, 0.60, yr2 - 0.42, 1.23, 0.84, "3 级 R||L||C\n(高频谐振)", fc=BG, ec=BLUE, tc=NAVY, fontsize=8.5, lw=1.5, zorder=3)
    ax2.plot([0.60, 0.35], [yr2, yr2], color=NAVY, lw=1.8, zorder=4)
    draw_node(ax2, 0.35, yr2, filled=False, r=0.08)
    ax2.text(0.35, yr2 - 0.36, "P2", ha="center", va="center", fontsize=9.5, color=NAVY, fontweight="bold", zorder=5)

    ax2.text(3.1, 0.45, "特点：全部支路串联；纯物理正元件，按经验拓扑拟合", ha="center", va="center", fontsize=8.6, color=BLUE, fontweight="bold", zorder=5)

    plt.tight_layout(w_pad=0.7)
    save_png(fig, "v2_09_cap_circuit_cmp.png")


# ---------------------------------------------------------------------------
# 10. AC 3-way Comparison (ngspice Ours vs Vendor .mod vs Raw .s2p)
# ---------------------------------------------------------------------------
def make_cap_ac_cmp(arr, res):
    f = arr["f"]
    S_d, S_o, S_v = arr["S_data"], arr["S_ours"], arr["S_vend"]
    Z_d, Z_o, Z_v = arr["Z_data"], arr["Z_ours"], arr["Z_vend"]

    fig, axes = plt.subplots(1, 3, figsize=(12.2, 4.1))

    # (a) |S21| dB
    ax = axes[0]
    ax.semilogx(f, 20 * np.log10(np.abs(S_d[:, 1, 0])), color=NAVY, lw=2.8, label="原始 .s2p")
    ax.semilogx(f, 20 * np.log10(np.abs(S_v[:, 1, 0])), color=BLUE, lw=2.0, ls="-.", label="官方 .mod")
    ax.semilogx(f, 20 * np.log10(np.abs(S_o[:, 1, 0])), color=RED, lw=1.6, ls="--", label="VF 导纳综合电路")
    ax.set_title(r"a) $|S_{21}|$ 插入损耗（三线基本重合）", fontsize=10, fontweight="bold", loc="left", color=NAVY)
    ax.set_xlabel("频率 [Hz]")
    ax.set_ylabel(r"$|S_{21}|$ [dB]")
    ax.legend(loc="lower right", fontsize=8.5)

    # (b) |Z| impedance magnitude (shows exact SRF match!)
    ax = axes[1]
    ax.loglog(f, np.abs(Z_d), color=NAVY, lw=2.8, label="原始 .s2p")
    ax.loglog(f, np.abs(Z_v), color=BLUE, lw=2.0, ls="-.", label="官方 .mod")
    ax.loglog(f, np.abs(Z_o), color=RED, lw=1.6, ls="--", label="VF 导纳综合电路")
    ax.scatter([res["srf_data_hz"]], [res["zmin_data_ohm"]], s=65, color=GREEN, zorder=6)
    ax.annotate(f"SRF 完全对齐\n26.62 MHz / 20.8 mΩ",
                xy=(res["srf_data_hz"], res["zmin_data_ohm"]),
                xytext=(1.5e5, 8e-2),
                arrowprops=dict(arrowstyle="->", color=GREEN, lw=1.4),
                fontsize=8.5, color=GREEN, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.22", fc=GREEN_BG, ec=GREEN, lw=1.0))
    ax.set_title("b) 等效阻抗 |Z|（自谐振谷精准对齐）", fontsize=10, fontweight="bold", loc="left", color=NAVY)
    ax.set_xlabel("频率 [Hz]")
    ax.set_ylabel("|Z| [Ω]")
    ax.legend(loc="upper right", fontsize=8.5)

    # (c) Error residual |dS21| in mdB
    ax = axes[2]
    err_o = np.abs(20 * np.log10(np.abs(S_o[:, 1, 0])) - 20 * np.log10(np.abs(S_d[:, 1, 0]))) * 1e3
    err_v = np.abs(20 * np.log10(np.abs(S_v[:, 1, 0])) - 20 * np.log10(np.abs(S_d[:, 1, 0]))) * 1e3
    ax.semilogx(f, err_v, color=BLUE, lw=1.8, alpha=0.85, label=f"官方 .mod (rms {res['ac_vendor']['S21_db_rms']*1e3:.2f} mdB)")
    ax.semilogx(f, err_o, color=RED, lw=1.8, label=f"我们电路 (rms {res['ac_ours']['S21_db_rms']*1e3:.2f} mdB)")
    ax.set_title(r"c) $|\Delta S_{21}|$ 绝对残差（毫分贝 mdB）", fontsize=10, fontweight="bold", loc="left", color=NAVY)
    ax.set_xlabel("频率 [Hz]")
    ax.set_ylabel(r"$|\Delta S_{21}|$ [mdB]")
    ax.legend(loc="upper left", fontsize=8.2)

    plt.tight_layout(w_pad=1.2)
    save_png(fig, "v2_10_cap_ac_cmp.png")


# ---------------------------------------------------------------------------
# 11. Time-Domain Transient Step Comparison
# ---------------------------------------------------------------------------
def make_cap_tran_cmp(arr, res):
    t = arr["t_tr"] * 1e9  # ns
    v_in = arr["v_in"]
    v_o = arr["v_ours"]
    v_v = arr["v_vend"]
    dv_uv = (v_o - v_v) * 1e6  # uV

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 4.2))

    # Left: waveforms
    ax1.plot(t, v_in, color=MUTED, lw=1.4, ls=":", label="输入激励 V_in (1V / 0.2ns)")
    ax1.plot(t, v_v, color=BLUE, lw=2.8, label="Murata 官方 .mod 输出")
    ax1.plot(t, v_o, color=RED, lw=1.6, ls="--", label="VF 导纳综合电路输出")
    ax1.set_title("a) ngspice 时域瞬态响应（50 Ω 源/负载）", fontsize=10.2, fontweight="bold", loc="left", color=NAVY)
    ax1.set_xlabel("时间 [ns]")
    ax1.set_ylabel("电压 [V]")
    ax1.set_xlim(0, 15)
    ax1.legend(loc="lower right", fontsize=8.8)

    # Right: microvolt difference
    ax2.plot(t, dv_uv, color=RED, lw=1.6)
    ax2.axhline(0, color=SLATE, lw=0.8)
    ax2.fill_between(t, dv_uv, 0, color=RED, alpha=0.12)
    ax2.text(20, max(abs(dv_uv)) * 0.65,
             f"最大偏差：{res['tran_max_diff_v']*1e6:.2f} µV\n仅占幅值 {res['tran_ppm']:.1f} ppm！\n完全稳定，无任何发散",
             ha="center", va="center", fontsize=9.5, color=GREEN, fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.3", fc=GREEN_BG, ec=GREEN, lw=1.2))
    ax2.set_title("b) 两套截然不同拓扑的时域输出差值", fontsize=10.2, fontweight="bold", loc="left", color=NAVY)
    ax2.set_xlabel("时间 [ns]")
    ax2.set_ylabel("V_ours − V_vendor [µV]")
    ax2.set_xlim(0, 40)

    plt.tight_layout(w_pad=1.4)
    save_png(fig, "v2_11_cap_tran_cmp.png")


# ---------------------------------------------------------------------------
# 12. IdEM 8-step visual pipeline diagram
# ---------------------------------------------------------------------------
def make_idem_pipeline():
    fig, ax = plt.subplots(figsize=(11.6, 4.7))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 5.0)
    ax.axis("off")

    top_steps = [
        ("① 预处理", "频段裁剪 / 加权\n互易强制 S = S^T", BLUE, BLUE_BG),
        ("② SK 极点重定位", "Sanathanan-Koerner\n线性化迭代", PURPLE, PURPLE_BG),
        ("③ 共享极点", "P×P 矩阵共用极点\n防止状态数爆炸", RED, RED_BG),
        ("④ 稳定翻转", "Pole Flipping\n强制 Re(p) < 0", AMBER, AMBER_BG),
    ]
    bot_steps = [
        ("⑧ 精修与综合", "导出 Foster / 状态空间\nLaplace / HSPICE RFM", GREEN, GREEN_BG),
        ("⑦ 无源性加强", "Hamiltonian 判据\n残差最小扰动压回 ≤1", RED, RED_BG),
        ("⑥ DC/频点约束", "钉住 s=0 与关键频点\n防止 PDN 低频漂移", BLUE, BLUE_BG),
        ("⑤ Adding & Skimming", "自动增阶 + 剔除假极点\n停滞判据自动收手", PURPLE, PURPLE_BG),
    ]

    w, h = 2.45, 1.55
    xs = [0.3, 3.25, 6.2, 9.15]

    for i, (t, d, c, bg) in enumerate(top_steps):
        draw_box(ax, xs[i], 2.95, w, h, t, fc=bg, ec=c, tc=c, fontsize=10.2, bold=True, sub=d, lw=1.7)
        if i < 3:
            draw_arrow(ax, xs[i] + w + 0.04, 3.72, xs[i + 1] - 0.04, 3.72, color=SLATE, lw=1.8)

    # Turn-down arrow from step 4 to step 5
    draw_arrow(ax, xs[3] + w / 2, 2.90, xs[3] + w / 2, 2.35, color=SLATE, lw=2.0)

    for i, (t, d, c, bg) in enumerate(bot_steps):
        draw_box(ax, xs[i], 0.72, w, h, t, fc=bg, ec=c, tc=c, fontsize=10.2, bold=True, sub=d, lw=1.7)
        if i > 0:
            draw_arrow(ax, xs[i] - 0.04, 1.50, xs[i - 1] + w + 0.04, 1.50, color=SLATE, lw=1.8)

    ax.text(6.0, 0.25, "来源：本机 idem_replica 对 CST idemmp_fitting.exe 的逆向复刻（实测 163 端口 112 s / 1.1 GB 峰值内存）",
            ha="center", va="center", fontsize=9.2, color=SLATE,
            bbox=dict(boxstyle="round,pad=0.28", fc=CARD, ec=BORDER, lw=1.0))
    save_png(fig, "v2_12_idem_pipeline.png")


# ---------------------------------------------------------------------------
# 13. IdEM Order/Delay Wall + Passivity Enforcement (from part2_results.json)
# ---------------------------------------------------------------------------
def make_idem_passivity_order():
    p2 = json.loads((OUT / "part2_results.json").read_text(encoding="utf-8"))
    a2 = np.load(OUT / "part2_arrays.npz")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.2))

    # Left: Order vs error (smooth vs delay wall)
    ords_s = [r["order"] for r in p2["fixed_order"]]
    err_s = [r["rel_rms"] for r in p2["fixed_order"]]
    ords_d = [r["order"] for r in p2["delay"]["curve"]]
    err_d = [r["rel_rms"] for r in p2["delay"]["curve"]]

    ax1.semilogy(ords_s, err_s, "o-", color=BLUE, lw=2.2, ms=5.5, label=r"4 端口平滑通道（120 阶达 $10^{-14}$）")
    ax1.semilogy(ords_d, err_d, "s--", color=RED, lw=2.2, ms=5.5, label="合成 3.34 ns 延迟通道（160 阶仍 0.20）")
    ax1.set_title("a) 阶数收敛 vs 延迟墙（相位转 133 圈）", fontsize=10.2, fontweight="bold", loc="left", color=NAVY)
    ax1.set_xlabel("模型阶数")
    ax1.set_ylabel("相对 RMS 误差")
    ax1.legend(loc="lower left", fontsize=8.5)

    # Right: Passivity enforcement before/after
    f_ghz = a2["f"] / 1e9
    s_raw = a2["smax_data"]
    s_bef = a2["smax_before"]
    s_aft = a2["smax_after"]

    ax2.plot(f_ghz, s_raw, color=NAVY, lw=1.6, alpha=0.75, label=f"原始数据 (max={s_raw.max():.3f})")
    ax2.plot(f_ghz, s_bef, color=RED, lw=2.0, label=f"VF 拟合前 (max={s_bef.max():.3f}, 非无源!)")
    ax2.plot(f_ghz, s_aft, color=GREEN, lw=2.2, ls="--", label=f"无源加强后 (max={s_aft.max():.3f} ≤ 1)")
    ax2.axhline(1.0, color=AMBER, lw=1.4, ls=":")
    ax2.fill_between(f_ghz, 1.0, np.maximum(s_bef, 1.0), color=RED, alpha=0.14)
    ax2.set_title(r"b) 无源性加强实测：把越线峰值压回 $\sigma_{\max} \leq 1$", fontsize=10.2, fontweight="bold", loc="left", color=NAVY)
    ax2.set_xlabel("频率 [GHz]")
    ax2.set_ylabel(r"最大奇异值 $\sigma_{\max}(S)$")
    ax2.set_ylim(0.75, 1.38)
    ax2.legend(loc="upper right", fontsize=8.3)

    plt.tight_layout(w_pad=1.4)
    save_png(fig, "v2_13_idem_passivity_order.png")


# ---------------------------------------------------------------------------
# ANIMATION 1: s-Plane Poles <-> Time-Domain Impulse Response
# ---------------------------------------------------------------------------
def make_anim_splane():
    # 4 pedagogical keyframes with smooth interpolation between them
    cases = [
        ("状态 1：负实极点（左半平面实轴）", -1.6, 0.0, BLUE, "稳定 · 单调指数衰减  h(t) = e^(−1.6t)"),
        ("状态 2：轻阻尼共轭复极点对（左半平面）", -0.45, 5.5, GREEN, "稳定 · 阻尼振荡衰减  h(t) = e^(−0.45t)cos(5.5t)"),
        ("状态 3：重阻尼共轭复极点对（左移）", -1.8, 4.0, PURPLE, "稳定 · 衰减加快（实部越负衰减越快）"),
        ("状态 4：越过虚轴进入右半平面（危险！）", +0.55, 4.8, RED, "不稳定！指数爆炸发散 → 必须 Pole Flipping 翻回左半平面"),
    ]
    t = np.linspace(0, 5.0, 260)
    frames = []
    durations = []

    def render_frame(title, alpha, beta, color, desc):
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.2))
        fig.suptitle(title, fontsize=12, fontweight="bold", color=color, y=0.98)

        # Left: s-plane
        ax1.axvspan(0, 1.6, color=RED_BG, alpha=0.85, zorder=0)
        ax1.axvspan(-2.8, 0, color=GREEN_BG, alpha=0.45, zorder=0)
        ax1.axhline(0, color=NAVY, lw=1.0)
        ax1.axvline(0, color=NAVY, lw=1.4)
        ax1.text(-1.4, 6.2, "左半平面 (Re < 0)\n稳定区 (OK)", ha="center", va="center", fontsize=9, color=GREEN, fontweight="bold")
        ax1.text(0.8, 6.2, "右半平面\n发散区 (BAD)", ha="center", va="center", fontsize=9, color=RED, fontweight="bold")

        if abs(beta) < 0.15:
            ax1.scatter([alpha], [0], marker="x", s=160, color=color, lw=3.2, zorder=6)
            ax1.annotate(f"a = {alpha:+.2f}", xy=(alpha, 0), xytext=(alpha - 0.15, 1.4),
                         fontsize=9.5, color=color, fontweight="bold",
                         arrowprops=dict(arrowstyle="->", color=color, lw=1.3))
        else:
            ax1.scatter([alpha, alpha], [beta, -beta], marker="x", s=160, color=color, lw=3.2, zorder=6)
            ax1.plot([alpha, alpha], [-beta, beta], color=color, ls=":", lw=1.1, alpha=0.6)
            ax1.annotate(f"$a_1 = {alpha:+.2f} + j{beta:.1f}$", xy=(alpha, beta), xytext=(-2.65, beta + 0.5),
                         fontsize=8.8, color=color, fontweight="bold",
                         arrowprops=dict(arrowstyle="->", color=color, lw=1.2))
            ax1.annotate(f"$a_2 = {alpha:+.2f} - j{beta:.1f}$", xy=(alpha, -beta), xytext=(-2.65, -beta - 0.8),
                         fontsize=8.8, color=color, fontweight="bold",
                         arrowprops=dict(arrowstyle="->", color=color, lw=1.2))

        ax1.set_xlim(-2.8, 1.6)
        ax1.set_ylim(-7.5, 7.5)
        ax1.set_xlabel("实部 Re(s) = α（决定衰减/发散速度）", fontsize=9.2)
        ax1.set_ylabel("虚部 Im(s) = β（决定振荡频率）", fontsize=9.2)
        ax1.set_title("复平面（s 平面）极点位置", fontsize=10, color=NAVY, fontweight="bold")

        # Right: time-domain impulse response
        env = np.exp(alpha * t)
        if abs(beta) < 0.15:
            y = env
        else:
            y = env * np.cos(beta * t)
        ax2.axhline(0, color=MUTED, lw=0.9)
        ax2.plot(t, env, color=SLATE, ls="--", lw=1.1, alpha=0.65, label="包络线 ±e^(αt)")
        if abs(beta) >= 0.15:
            ax2.plot(t, -env, color=SLATE, ls="--", lw=1.1, alpha=0.65)
        ax2.plot(t, y, color=color, lw=2.5, label="脉冲响应 h(t)")
        ax2.set_xlim(0, 5.0)
        ax2.set_ylim(-2.6, 2.6)
        ax2.set_xlabel("时间 t [ns]", fontsize=9.2)
        ax2.set_ylabel("时域响应 h(t)", fontsize=9.2)
        ax2.set_title("对应时域响应波形", fontsize=10, color=NAVY, fontweight="bold")
        ax2.legend(loc="upper right", fontsize=8.5)
        ax2.text(2.5, -2.2, desc, ha="center", va="center", fontsize=8.8, color=color, fontweight="bold",
                 bbox=dict(boxstyle="round,pad=0.25", fc=CARD, ec=color, lw=1.0))

        plt.tight_layout(rect=[0, 0, 1, 0.92])
        return fig_to_pil(fig, dpi=125)

    for idx, (title, a, b, col, desc) in enumerate(cases):
        # Hold on each keyframe
        frames.append(render_frame(title, a, b, col, desc))
        durations.append(2200)
        # Smooth transition to next keyframe
        next_t, a2, b2, col2, desc2 = cases[(idx + 1) % len(cases)]
        n_trans = 6
        for k in range(1, n_trans):
            u = k / n_trans
            # ease in-out
            u = u * u * (3 - 2 * u)
            aa = a + (a2 - a) * u
            bb = b + (b2 - b) * u
            cc = RED if aa > 0.02 else (col if u < 0.5 else col2)
            frames.append(render_frame("极点平滑移动中……", aa, bb, cc, f"α = {aa:+.2f},  β = {bb:.1f}"))
            durations.append(110)

    save_gif(frames, "anim_01_splane_poles.gif", durations)


# ---------------------------------------------------------------------------
# ANIMATION 2: Vector Fitting Iterative Pole Relocation (Real 3-pair data!)
# ---------------------------------------------------------------------------
def make_anim_vf_iter(res):
    tr = res["toy_vf_trace"]
    f = np.array(tr["f_ghz"])
    true_db = np.array(tr["true_mag_db"])
    true_re = np.array([r for r, im in zip(tr["true_poles_re"], tr["true_poles_im"]) if im > 0])
    true_f = np.array(tr["true_f_ghz"])
    hist = tr["history"][:4]  # Iter 0, 1, 2, 3

    frames = []
    durations = []

    def render_step(step_label, p_re, p_f, mag_db, rel_rms, badge_col, prev_re=None, prev_f=None):
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.3), gridspec_kw={"width_ratios": [1.0, 1.35]})
        fig.suptitle(f"Vector Fitting 迭代实景：{step_label}    （相对误差 RMS = {rel_rms*100:.2f}%）",
                     fontsize=11.5, fontweight="bold", color=badge_col, y=0.98)

        # Left: Upper-half s-plane (alpha vs f_GHz)
        ax1.scatter(true_re, true_f, marker="+", s=190, color=NAVY, lw=2.6, zorder=5, label="真实极点位置")
        if prev_re is not None:
            for r0, f0, r1, f1 in zip(prev_re, prev_f, p_re, p_f):
                ax1.annotate("", xy=(r1, f1), xytext=(r0, f0),
                             arrowprops=dict(arrowstyle="->", color=AMBER, lw=1.6, ls="--"))
        ax1.scatter(p_re, p_f, marker="o", s=110, facecolors=badge_col, edgecolors="white", lw=1.5, zorder=6, label="当前 VF 极点")
        ax1.axvline(0, color=RED, lw=1.2, ls=":")
        ax1.set_xlim(-0.62, 0.08)
        ax1.set_ylim(0.0, 4.9)
        ax1.set_xlabel("极点实部 α（阻尼）", fontsize=9.2)
        ax1.set_ylabel("极点频率 β / 2π [GHz]", fontsize=9.2)
        ax1.set_title("a) s 平面：极点一步步走向真实位置", fontsize=10, color=NAVY, fontweight="bold")
        ax1.legend(loc="lower left", fontsize=8.5)

        # Right: Frequency response curve
        ax2.plot(f, true_db, color=NAVY, lw=2.2, alpha=0.75, label="目标频域数据 |H(jω)|")
        ax2.plot(f, mag_db, color=badge_col, lw=2.3, ls="--", label="当前有理拟合曲线")
        for pf in p_f:
            ax2.axvline(pf, color=badge_col, lw=0.9, ls=":", alpha=0.5)
        ax2.set_xlim(0.05, 5.0)
        ax2.set_ylim(-38, 12)
        ax2.set_xlabel("频率 [GHz]", fontsize=9.2)
        ax2.set_ylabel("幅度 |H| [dB]", fontsize=9.2)
        ax2.set_title("b) 频域响应：从严重错位到完美贴合", fontsize=10, color=NAVY, fontweight="bold")
        ax2.legend(loc="lower right", fontsize=8.5)

        plt.tight_layout(rect=[0, 0, 1, 0.92])
        return fig_to_pil(fig, dpi=125)

    labels = [
        ("Iter 0：初始猜想极点（乱猜在 0.4 / 1.3 / 2.8 GHz）", AMBER),
        ("Iter 1：解一次 σ(s) 特征值 → 极点大步跳近谐振峰", BLUE),
        ("Iter 2：第二轮精修 → 3 对极点全部锁定！", GREEN),
        ("Iter 3：收敛确认（极点不再移动，σ(s) → 1）", GREEN),
    ]

    for i in range(len(hist)):
        h = hist[i]
        p_re = np.array([r for r, im in zip(h["poles_re"], h["poles_im"]) if im > 0])
        p_f = np.array(h["poles_f_ghz"])
        mag = np.array(h["mag_db"])
        prev_re = np.array([r for r, im in zip(hist[i - 1]["poles_re"], hist[i - 1]["poles_im"]) if im > 0]) if i > 0 else None
        prev_f = np.array(hist[i - 1]["poles_f_ghz"]) if i > 0 else None
        frames.append(render_step(labels[i][0], p_re, p_f, mag, h["rel_rms"], labels[i][1], prev_re, prev_f))
        durations.append(2400 if i != 3 else 2800)

        # Interpolate smoothly to next iter (for i=0,1)
        if i < 2:
            hn = hist[i + 1]
            p_re2 = np.array([r for r, im in zip(hn["poles_re"], hn["poles_im"]) if im > 0])
            p_f2 = np.array(hn["poles_f_ghz"])
            mag2 = np.array(hn["mag_db"])
            for k in range(1, 6):
                u = k / 6.0
                u = u * u * (3 - 2 * u)
                frames.append(render_step(
                    f"Iter {i} → Iter {i+1}：计算 " + r"$\mathrm{eig}(A - b\tilde{c}^T)$ 搬移极点…",
                    p_re + (p_re2 - p_re) * u,
                    p_f + (p_f2 - p_f) * u,
                    mag + (mag2 - mag) * u,
                    h["rel_rms"] + (hn["rel_rms"] - h["rel_rms"]) * u,
                    PURPLE, p_re, p_f
                ))
                durations.append(120)

    save_gif(frames, "anim_02_vf_iteration.gif", durations)


# ---------------------------------------------------------------------------
# ANIMATION 3: 884.pdf Fig. 5 Step-by-Step Parallel Circuit Assembly
# ---------------------------------------------------------------------------
def make_anim_884_assembly():
    frames = []
    durations = []

    stages = [
        (0, "起点：Vector Fitting 输出一条支路的导纳有理函数（式 7）"),
        (1, r"第 1 项：常数项 $d$ → 并联电阻 $R_0 = 1/d$"),
        (2, r"第 2 项：一次项 $s\cdot e$ → 并联电容 $C_0 = e$"),
        (3, r"第 3 项：$M$ 个实极点 → 并联 $M$ 条串联 R-L 支路（式 10）"),
        (4, r"第 4 项：$(N-M)/2$ 对共轭复极点 → 并联四元件 RLC 支路（式 13）"),
        (5, "拼装完成：局部等效电路（文献图 5，全部导纳项直接并联）"),
    ]

    for stage, subtitle in stages:
        fig, ax = plt.subplots(figsize=(10.5, 4.6))
        ax.set_xlim(0, 12)
        ax.set_ylim(0, 5.2)
        ax.axis("off")

        ax.text(6.0, 4.92, subtitle, ha="center", va="center", fontsize=11.5, color=NAVY, fontweight="bold")

        # Top formula bar with term highlighting
        terms = [
            (0.4, 1.35, r"$Y(s) =$", NAVY, CARD, True),
            (1.85, 1.05, r"$d$", BLUE, BLUE_BG if stage >= 1 else CARD, stage >= 1),
            (3.0, 1.3, r"$+\; s e$", GREEN, GREEN_BG if stage >= 2 else CARD, stage >= 2),
            (4.4, 2.75, r"$+\; \sum_{m=1}^{M}\frac{c_m}{s-a_m}$", AMBER, AMBER_BG if stage >= 3 else CARD, stage >= 3),
            (7.25, 4.35, r"$+\; \sum \left(\frac{c_1}{s-a_1}+\frac{c_2}{s-a_2}\right)$", RED, RED_BG if stage >= 4 else CARD, stage >= 4),
        ]
        for idx_t, (tx, tw, txt, col, bg, active) in enumerate(terms):
            ec = col if active else BORDER
            lw = 2.2 if (stage == idx_t and idx_t > 0) else (1.3 if active else 0.9)
            draw_box(ax, tx, 3.85, tw, 0.78, txt, fc=bg, ec=ec, tc=col if active else MUTED, fontsize=10.5, lw=lw)

        # Busbars (Top = Node A, Bottom = Node B)
        yT, yB = 3.15, 0.65
        ax.plot([0.7, 11.3], [yT, yT], color=NAVY, lw=2.2)
        ax.plot([0.7, 11.3], [yB, yB], color=NAVY, lw=2.2)
        draw_node(ax, 0.7, yT, filled=False, r=0.09)
        draw_node(ax, 0.7, yB, filled=False, r=0.09)
        ax.text(0.35, yT, "A", ha="center", va="center", fontsize=11, color=NAVY, fontweight="bold")
        ax.text(0.35, yB, "B", ha="center", va="center", fontsize=11, color=NAVY, fontweight="bold")

        # Branch 1: R0 = 1/d
        if stage >= 1:
            col = BLUE
            draw_node(ax, 2.1, yT, color=col, r=0.07)
            draw_node(ax, 2.1, yB, color=col, r=0.07)
            draw_resistor_v(ax, 2.1, yB, yT, r"$R_0=\frac{1}{d}$", color=col, lw=2.0, dx=0.14, label_dx=0.22, fontsize=9.2)
            if stage == 1:
                draw_arrow(ax, 2.35, 3.82, 2.1, 3.25, color=col, lw=1.8)

        # Branch 2: C0 = e
        if stage >= 2:
            col = GREEN
            draw_node(ax, 3.75, yT, color=col, r=0.07)
            draw_node(ax, 3.75, yB, color=col, r=0.07)
            draw_capacitor_v(ax, 3.75, yB, yT, r"$C_0=e$", color=col, lw=2.0, gap=0.12, plate=0.24, label_dx=0.30, fontsize=9.2)
            if stage == 2:
                draw_arrow(ax, 3.65, 3.82, 3.75, 3.25, color=col, lw=1.8)

        # Branch 3: M series RL branches
        if stage >= 3:
            col = AMBER
            for bx, blbl in [(5.45, r"$RL_1$"), (6.55, r"$RL_M$")]:
                draw_node(ax, bx, yT, color=col, r=0.07)
                draw_node(ax, bx, yB, color=col, r=0.07)
                draw_resistor_v(ax, bx, 1.9, yT, "", color=col, lw=1.8, dx=0.12)
                draw_inductor_v(ax, bx, yB, 1.9, "", color=col, lw=1.8, r=0.10, n_loops=4)
                ax.text(bx, 0.32, blbl, ha="center", va="center", fontsize=8.8, color=col, fontweight="bold")
            ax.text(6.0, 1.9, "···", ha="center", va="center", fontsize=14, color=col, fontweight="bold")
            if stage == 3:
                draw_arrow(ax, 5.75, 3.82, 5.95, 3.25, color=col, lw=1.8)

        # Branch 4: (N-M)/2 four-element RLC branches
        if stage >= 4:
            col = RED
            for bx, blbl in [(8.35, r"$RLC_1$"), (10.35, r"$RLC_K$")]:
                draw_node(ax, bx, yT, color=col, r=0.07)
                draw_node(ax, bx, yB, color=col, r=0.07)
                # Top: R1 then L1
                draw_resistor_v(ax, bx, 2.38, yT, "", color=col, lw=1.8, dx=0.11)
                draw_inductor_v(ax, bx, 1.68, 2.38, "", color=col, lw=1.8, r=0.08, n_loops=3)
                # Bottom fork: R2 || C1
                ax.plot([bx - 0.38, bx + 0.38], [1.68, 1.68], color=col, lw=1.7)
                ax.plot([bx - 0.38, bx + 0.38], [0.95, 0.95], color=col, lw=1.7)
                ax.plot([bx, bx], [0.95, yB], color=col, lw=1.7)
                draw_resistor_v(ax, bx - 0.38, 0.95, 1.68, "", color=col, lw=1.6, dx=0.09)
                draw_capacitor_v(ax, bx + 0.38, 0.95, 1.68, "", color=col, lw=1.6, gap=0.09, plate=0.16)
                ax.text(bx, 0.32, blbl, ha="center", va="center", fontsize=8.8, color=col, fontweight="bold")
            ax.text(9.35, 1.9, "···", ha="center", va="center", fontsize=14, color=col, fontweight="bold")
            if stage == 4:
                draw_arrow(ax, 9.3, 3.82, 9.3, 3.25, color=col, lw=1.8)

        if stage == 5:
            ax.text(6.0, 0.12, "导纳相加 = 支路并联！把此局部电路分别填入图 1（3 条）或图 2（10 条），即得完整网表。",
                    ha="center", va="center", fontsize=9.5, color=GREEN, fontweight="bold",
                    bbox=dict(boxstyle="round,pad=0.25", fc=GREEN_BG, ec=GREEN, lw=1.2))

        plt.tight_layout()
        frames.append(fig_to_pil(fig, dpi=125))
        durations.append(2200 if stage < 5 else 3000)

    save_gif(frames, "anim_03_884_assembly.gif", durations)


# ---------------------------------------------------------------------------
# 14. Impedance-domain 100% Positive Series Synthesis + 31-element 1:1 parity
# ---------------------------------------------------------------------------
def make_series_pos_match():
    pos = json.loads((OUT / "cap_series_pos_results.json").read_text(encoding="utf-8"))

    # Official Murata .mod values (all 31 elements, paired 1-to-1)
    pairs = [
        # (name, type, vendor, ours)
        ("C1", "C", 9.73e-8, pos["main_rc"]["C"]),
        ("R100", "R", 5.00e9, pos["main_rc"]["R"]),
        ("L2", "L", 1.90e-10, pos["L_ser_h"]),
        ("R3", "R", 1.58e-2, pos["R_ser_ohm"]),
        ("C4", "C", 1.12e-5, pos["rc_stages"][0]["C"]),
        ("R4", "R", 355.0, pos["rc_stages"][0]["R"]),
        ("C5", "C", 1.82e-5, pos["rc_stages"][1]["C"]),
        ("R5", "R", 39.8, pos["rc_stages"][1]["R"]),
        ("C6", "C", 1.24e-5, pos["rc_stages"][2]["C"]),
        ("R6", "R", 9.11, pos["rc_stages"][2]["R"]),
        ("C7", "C", 1.18e-5, pos["rc_stages"][3]["C"]),
        ("R7", "R", 1.35, pos["rc_stages"][3]["R"]),
        ("C8", "C", 9.68e-6, pos["rc_stages"][4]["C"]),
        ("R8", "R", 1.66e-1, pos["rc_stages"][4]["R"]),
        ("C9", "C", 1.30e-5, pos["rc_stages"][5]["C"]),
        ("R9", "R", 1.99e-2, pos["rc_stages"][5]["R"]),
        ("C10", "C", 9.01e-6, pos["rc_stages"][6]["C"]),
        ("R10", "R", 1.08e-2, pos["rc_stages"][6]["R"]),
        ("L11", "L", 2.03e-11, pos["rl_stages"][0]["L"]),
        ("R11", "R", 2.10e-1, pos["rl_stages"][0]["R"]),
        ("L12", "L", 9.15e-11, pos["rl_stages"][1]["L"]),
        ("R12", "R", 7.33e-2, pos["rl_stages"][1]["R"]),
        ("C13", "C", 4.11e-7, pos["rlc_stages"][0]["C"]),
        ("L13", "L", 2.04e-11, pos["rlc_stages"][0]["L"]),
        ("R13", "R", 1.58e-2, pos["rlc_stages"][0]["R"]),
        ("C14", "C", 3.37e-7, pos["rlc_stages"][1]["C"]),
        ("L14", "L", 1.39e-11, pos["rlc_stages"][1]["L"]),
        ("R14", "R", 1.81e-2, pos["rlc_stages"][1]["R"]),
        ("C15", "C", 8.84e-12, pos["rlc_stages"][2]["C"]),
        ("L15", "L", 3.54e-11, pos["rlc_stages"][2]["L"]),
        ("R15", "R", 6.00, pos["rlc_stages"][2]["R"]),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.6), gridspec_kw={"width_ratios": [1.18, 1.0]})

    # Left: 3 positive impedance-domain synthesis rules
    ax1.set_xlim(0, 6.8)
    ax1.set_ylim(0, 5.2)
    ax1.axis("off")
    ax1.text(3.4, 4.92, "a) 阻抗域 Z(s) 全正元件综合公式（消除负值的关键）", ha="center", va="center",
             fontsize=10.6, color=NAVY, fontweight="bold")

    # Rule 1: c_k > 0 -> R || C
    draw_box(ax1, 0.1, 3.32, 6.6, 1.32, "", fc=BLUE_BG, ec=BLUE, lw=1.4, zorder=1)
    ax1.text(0.32, 4.35, "① 实极点（留数 c > 0）→ 并联 R||C", ha="left", va="center", fontsize=9.6, color=BLUE, fontweight="bold", zorder=5)
    ax1.text(3.4, 3.76, r"$\frac{c_k}{s-a_k} = \frac{1/C}{s + 1/(RC)} \;\Rightarrow\; C=\frac{1}{c_k}>0,\;\; R=-\frac{c_k}{a_k}>0$",
             ha="center", va="center", fontsize=9.8, color=NAVY, zorder=5)

    # Rule 2: c_k < 0 -> (R || L) - R (absorb -R into d!)
    draw_box(ax1, 0.1, 1.72, 6.6, 1.42, "", fc=RED_BG, ec=RED, lw=1.6, zorder=1)
    ax1.text(0.32, 2.86, "② 实极点（留数 c < 0）→ 并联 R||L，把 −R 并入串联电阻 d！", ha="left", va="center", fontsize=9.4, color=RED, fontweight="bold", zorder=5)
    ax1.text(3.4, 2.34, r"$\frac{c_k}{s-a_k} = \frac{s R L}{R + s L} - R, \quad R=\frac{c_k}{a_k}>0,\;\; L=-\frac{c_k}{a_k^2}>0$",
             ha="center", va="center", fontsize=9.8, color=NAVY, zorder=5)
    ax1.text(3.4, 1.92, r"总串联电阻 $R_{\mathrm{ser}} = d - \sum R_{RL} = 0.299 - 0.283 = 0.0158\,\Omega > 0$",
             ha="center", va="center", fontsize=8.8, color=RED, fontweight="bold", zorder=5)

    # Rule 3: conjugate pair -> R || L || C
    draw_box(ax1, 0.1, 0.18, 6.6, 1.36, "", fc=GREEN_BG, ec=GREEN, lw=1.4, zorder=1)
    ax1.text(0.32, 1.26, "③ 共轭复极点对（满足 Foster 条件）→ 并联 R||L||C", ha="left", va="center", fontsize=9.5, color=GREEN, fontweight="bold", zorder=5)
    ax1.text(3.4, 0.68, r"$C=\frac{1}{2\gamma}>0,\quad R=\frac{\gamma}{\alpha}>0,\quad L=\frac{2\gamma}{\alpha^2+\beta^2}>0$　(加串联 $L_{\mathrm{ser}}=e$)",
             ha="center", va="center", fontsize=9.5, color=NAVY, zorder=5)

    # Right: Log-log parity plot of all 31 elements (21 orders of magnitude!)
    colors = {"R": RED, "L": BLUE, "C": GREEN}
    markers = {"R": "o", "L": "s", "C": "^"}
    labels_cn = {"R": "电阻 R [Ω] (14 个)", "L": "电感 L [H] (6 个)", "C": "电容 C [F] (11 个)"}
    v_all = [x[2] for x in pairs]
    o_all = [x[3] for x in pairs]
    lo, hi = min(v_all) * 0.3, max(v_all) * 3.0
    ax2.loglog([lo, hi], [lo, hi], color=SLATE, lw=1.3, ls="--", zorder=2, label="理想一致线 y = x")
    for kind in ("R", "L", "C"):
        vs = [x[2] for x in pairs if x[1] == kind]
        os_ = [x[3] for x in pairs if x[1] == kind]
        ax2.loglog(vs, os_, markers[kind], color=colors[kind], ms=6.8, alpha=0.9, zorder=5, label=labels_cn[kind])

    rel_diffs = [abs(o - v) / v for _, _, v, o in pairs]
    ax2.text(3e-10, 3e5,
             f"全部 31 个元件 100% 为正！\n跨越 21 个数量级\n相对偏差中位数：{np.median(rel_diffs)*100:.2f}%\n最大偏差：{max(rel_diffs)*100:.2f}%（官方 3 位有效数字舍入）",
             fontsize=8.6, color=NAVY, fontweight="bold",
             bbox=dict(boxstyle="round,pad=0.32", fc=AMBER_BG, ec=AMBER, lw=1.1))
    ax2.set_xlim(lo, hi)
    ax2.set_ylim(lo, hi)
    ax2.set_xlabel("Murata 官方 .mod 元件值（SI 单位）")
    ax2.set_ylabel("从 .s2p 拟合反推的元件值（SI 单位）")
    ax2.set_title("b) 31 个元件逐一核对：几乎完全重合", fontsize=10.4, fontweight="bold", loc="left", color=NAVY)
    ax2.legend(loc="lower right", fontsize=8.3)

    plt.tight_layout(w_pad=1.2)
    save_png(fig, "v2_14_series_pos_match.png")


# ---------------------------------------------------------------------------
# 15. Z-parameter 2-Port T-Network + KVL Mapping (Dual of Pi-network!)
# ---------------------------------------------------------------------------
def make_z_t2port():
    fig, ax = plt.subplots(figsize=(11.4, 4.7))
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 4.9)
    ax.axis("off")

    # Left half: T-network schematic (ZA left series, ZC right series, ZB middle shunt)
    ax.text(3.15, 4.55, "对偶拓扑：二端口 T 型等效电路（Z 参数映射）", ha="center", va="center",
            fontsize=10.8, color=NAVY, fontweight="bold")

    # Wires
    ax.plot([0.65, 1.15], [3.2, 3.2], color=NAVY, lw=2.0, zorder=4)
    ax.plot([2.55, 3.75], [3.2, 3.2], color=NAVY, lw=2.0, zorder=4)
    ax.plot([5.15, 5.65], [3.2, 3.2], color=NAVY, lw=2.0, zorder=4)
    ax.plot([3.15, 3.15], [3.2, 2.55], color=NAVY, lw=2.0, zorder=4)
    ax.plot([3.15, 3.15], [1.45, 1.00], color=NAVY, lw=2.0, zorder=4)
    ax.plot([0.65, 5.65], [1.00, 1.00], color=NAVY, lw=2.0, zorder=4)
    draw_ground(ax, 3.15, 1.00, scale=0.68)

    # Port terminals & center junctions
    for px, py in [(0.65, 3.2), (0.65, 1.00), (5.65, 3.2), (5.65, 1.00)]:
        draw_node(ax, px, py, filled=False, r=0.08)
    draw_node(ax, 3.15, 3.2, filled=True, r=0.07)
    draw_node(ax, 3.15, 1.00, filled=True, r=0.07)

    # ZA, ZC, ZB boxes
    draw_box(ax, 1.15, 2.88, 1.40, 0.64, r"$Z_A$", fc=BLUE_BG, ec=BLUE, tc=BLUE, fontsize=12, bold=True, lw=1.8, zorder=4)
    draw_box(ax, 3.75, 2.88, 1.40, 0.64, r"$Z_C$", fc=GREEN_BG, ec=GREEN, tc=GREEN, fontsize=12, bold=True, lw=1.8, zorder=4)
    draw_box(ax, 2.75, 1.45, 0.80, 1.10, r"$Z_B$", fc=RED_BG, ec=RED, tc=RED, fontsize=12, bold=True, lw=1.8, zorder=4)

    # Currents & Voltages
    draw_arrow(ax, 0.68, 3.68, 1.40, 3.68, color=BLUE, lw=1.8, text=r"$I_1$", text_offset=(0, 0.28), fontsize=11)
    draw_arrow(ax, 5.62, 3.68, 4.90, 3.68, color=GREEN, lw=1.8, text=r"$I_2$", text_offset=(0, 0.28), fontsize=11)
    ax.text(0.40, 2.05, r"$U_1$", ha="center", va="center", fontsize=12, color=NAVY, fontweight="bold")
    ax.text(0.65, 2.84, "+", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(0.65, 1.24, "−", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(5.90, 2.05, r"$U_2$", ha="center", va="center", fontsize=12, color=NAVY, fontweight="bold")
    ax.text(5.65, 2.84, "+", ha="center", va="center", fontsize=11, color=NAVY)
    ax.text(5.65, 1.24, "−", ha="center", va="center", fontsize=11, color=NAVY)

    # Special note under schematic for pure series devices
    draw_box(ax, 0.25, 0.05, 5.8, 0.50, "", fc=AMBER_BG, ec=AMBER, lw=1.1, zorder=2)
    ax.text(3.15, 0.30, r"特例：纯串联器件（$Z_B \to \infty$ 开路）→ 直接取 $Z_{\mathrm{ser}} = 1/Y_B = -1/Y_{12}$",
            ha="center", va="center", fontsize=8.7, color=NAVY, fontweight="bold", zorder=5)

    # Right half: KVL Derivation Cards
    draw_box(ax, 6.45, 3.45, 5.55, 1.15, "", fc=CARD, ec=BORDER, lw=1.3, zorder=2)
    ax.text(6.68, 4.30, r"二端口 Z 参数定义（由 S 转 $Z = Z_0(I+S)(I-S)^{-1}$）：", ha="left", va="center", fontsize=9.4, color=SLATE, fontweight="bold", zorder=5)
    ax.text(9.22, 3.78, r"$U_1 = Z_{11}I_1 + Z_{12}I_2,\qquad U_2 = Z_{21}I_1 + Z_{22}I_2$",
            ha="center", va="center", fontsize=10.5, color=NAVY, zorder=5)

    draw_box(ax, 6.45, 2.00, 5.55, 1.22, "", fc=CARD, ec=BORDER, lw=1.3, zorder=2)
    ax.text(6.68, 2.95, "按 T 型电路列 KVL 方程：", ha="left", va="center", fontsize=9.6, color=SLATE, fontweight="bold", zorder=5)
    ax.text(9.22, 2.40, r"$U_1 = (Z_A+Z_B)I_1 + Z_B I_2,\quad U_2 = Z_B I_1 + (Z_B+Z_C)I_2$",
            ha="center", va="center", fontsize=9.8, color=NAVY, zorder=5)

    draw_box(ax, 6.45, 0.30, 5.55, 1.45, "", fc=BLUE_BG, ec=BLUE, lw=1.8, zorder=2)
    ax.text(6.68, 1.48, r"对照系数（互易网络 $Z_{12} = Z_{21}$）：", ha="left", va="center", fontsize=10, color=BLUE, fontweight="bold", zorder=5)
    ax.text(9.22, 0.85, r"$Z_A = Z_{11}-Z_{12}, \quad Z_C = Z_{22}-Z_{12}, \quad Z_B = Z_{12}$",
            ha="center", va="center", fontsize=11.3, color=NAVY, fontweight="bold", zorder=5)

    draw_arrow(ax, 9.22, 3.42, 9.22, 3.25, color=SLATE, lw=1.4)
    draw_arrow(ax, 9.22, 1.97, 9.22, 1.78, color=BLUE, lw=1.6)
    save_png(fig, "v2_15_z_t2port.png")


# ---------------------------------------------------------------------------
# 16. Z-parameter Term-by-Term Series Synthesis Schematic (Dual of Fig. 3/4/5!)
# ---------------------------------------------------------------------------
def make_z_series_synth():
    fig, ax = plt.subplots(figsize=(11.6, 5.0))
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 5.3)
    ax.axis("off")

    # Top title + formula bar
    draw_box(ax, 0.25, 4.42, 11.7, 0.72, "", fc=CARD, ec=NAVY, lw=1.4, zorder=1)
    ax.text(6.1, 4.78,
            r"阻抗有理函数（阻抗相加 = 支路串联）：   $Z(s) = d + s\cdot e + \sum_{c_k>0}\frac{c_k}{s-a_k} + \sum_{c_k<0}\frac{c_k}{s-a_k} + \sum\left(\frac{c_1}{s-a_1}+\frac{c_2}{s-a_2}\right)$",
            ha="center", va="center", fontsize=10.2, color=NAVY, fontweight="bold", zorder=5)

    # Middle row: 4 branch mapping cards
    # Card 1: d + se -> R_ser + L_ser
    draw_box(ax, 0.25, 2.02, 2.45, 2.18, "", fc=CARD, ec=SLATE, lw=1.4, zorder=1)
    ax.text(1.48, 3.92, "① 常数与一次项", ha="center", va="center", fontsize=9.6, color=NAVY, fontweight="bold", zorder=5)
    draw_resistor_h(ax, 0.45, 1.48, 3.22, r"$R_{\mathrm{ser}}$", color=NAVY, lw=1.7, dy=0.11, label_dy=0.17, fontsize=9)
    draw_inductor_h(ax, 1.48, 2.52, 3.22, r"$L_{\mathrm{ser}}$", color=NAVY, lw=1.7, r=0.08, n_loops=4, label_dy=0.17, fontsize=9)
    ax.text(1.48, 2.42, r"$L_{\mathrm{ser}} = e$" + "\n" + r"$R_{\mathrm{ser}} = d - \sum R_{RL}$",
            ha="center", va="center", fontsize=9.0, color=SLATE, linespacing=1.45, zorder=5)

    # Card 2: Real pole c > 0 -> R || C
    draw_box(ax, 2.88, 2.02, 2.75, 2.18, "", fc=BLUE_BG, ec=BLUE, lw=1.5, zorder=1)
    ax.text(4.25, 3.92, "② 实极点（c > 0）→ R||C", ha="center", va="center", fontsize=9.6, color=BLUE, fontweight="bold", zorder=5)
    y0 = 3.22
    ax.plot([3.12, 3.45], [y0, y0], color=BLUE, lw=1.7, zorder=4)
    ax.plot([5.05, 5.38], [y0, y0], color=BLUE, lw=1.7, zorder=4)
    ax.plot([3.45, 3.45], [y0 - 0.30, y0 + 0.30], color=BLUE, lw=1.7, zorder=4)
    ax.plot([5.05, 5.05], [y0 - 0.30, y0 + 0.30], color=BLUE, lw=1.7, zorder=4)
    draw_resistor_h(ax, 3.45, 5.05, y0 + 0.30, "R", color=BLUE, lw=1.6, dy=0.09, label_dy=0.12, fontsize=8.8)
    draw_capacitor_h(ax, 3.45, 5.05, y0 - 0.30, "C", color=BLUE, lw=1.6, gap=0.09, plate=0.14, label_dy=-0.20, fontsize=8.8)
    ax.text(4.25, 2.34, r"$C = \frac{1}{c_k} > 0, \;\; R = -\frac{c_k}{a_k} > 0$",
            ha="center", va="center", fontsize=9.3, color=NAVY, zorder=5)

    # Card 3: Real pole c < 0 -> (R || L) - R
    draw_box(ax, 5.82, 2.02, 3.05, 2.18, "", fc=RED_BG, ec=RED, lw=1.6, zorder=1)
    ax.text(7.35, 3.92, "③ 实极点（c < 0）→ R||L 消负！", ha="center", va="center", fontsize=9.5, color=RED, fontweight="bold", zorder=5)
    ax.plot([6.10, 6.45], [y0, y0], color=RED, lw=1.7, zorder=4)
    ax.plot([8.25, 8.60], [y0, y0], color=RED, lw=1.7, zorder=4)
    ax.plot([6.45, 6.45], [y0 - 0.30, y0 + 0.30], color=RED, lw=1.7, zorder=4)
    ax.plot([8.25, 8.25], [y0 - 0.30, y0 + 0.30], color=RED, lw=1.7, zorder=4)
    draw_resistor_h(ax, 6.45, 8.25, y0 + 0.30, "R", color=RED, lw=1.6, dy=0.09, label_dy=0.12, fontsize=8.8)
    draw_inductor_h(ax, 6.45, 8.25, y0 - 0.30, "L", color=RED, lw=1.6, r=0.08, n_loops=4, label_dy=-0.24, fontsize=8.8)
    ax.text(7.35, 2.34, r"$R = \frac{c_k}{a_k}>0, \; L = -\frac{c_k}{a_k^2}>0$（$-R$ 并入 $d$）",
            ha="center", va="center", fontsize=8.6, color=NAVY, zorder=5)

    # Card 4: Conjugate pair -> R || L || C
    draw_box(ax, 9.05, 2.02, 2.90, 2.18, "", fc=GREEN_BG, ec=GREEN, lw=1.5, zorder=1)
    ax.text(10.50, 3.96, "④ 共轭复极点对 → R||L||C", ha="center", va="center", fontsize=9.4, color=GREEN, fontweight="bold", zorder=5)
    y4 = 3.15
    ax.plot([9.28, 9.60], [y4, y4], color=GREEN, lw=1.7, zorder=4)
    ax.plot([11.40, 11.72], [y4, y4], color=GREEN, lw=1.7, zorder=4)
    ax.plot([9.60, 9.60], [y4 - 0.32, y4 + 0.32], color=GREEN, lw=1.7, zorder=4)
    ax.plot([11.40, 11.40], [y4 - 0.32, y4 + 0.32], color=GREEN, lw=1.7, zorder=4)
    draw_resistor_h(ax, 9.60, 11.40, y4 + 0.32, "R", color=GREEN, lw=1.5, dy=0.065, label_dy=0.08, fontsize=8.0)
    draw_inductor_h(ax, 9.60, 11.40, y4, "L", color=GREEN, lw=1.5, r=0.065, n_loops=4, label_dy=0.07, fontsize=8.0)
    draw_capacitor_h(ax, 9.60, 11.40, y4 - 0.32, "C", color=GREEN, lw=1.5, gap=0.08, plate=0.10, label_dy=-0.14, fontsize=8.0)
    ax.text(10.50, 2.30, r"$C=\frac{1}{2\gamma},\;\; R=\frac{\gamma}{\alpha},\;\; L=\frac{2\gamma}{\alpha^2+\beta^2}$",
            ha="center", va="center", fontsize=8.8, color=NAVY, zorder=5)

    # Bottom row: Assembled Series Chain (Foster-I equivalent!)
    draw_box(ax, 0.25, 0.18, 11.7, 1.50, "", fc=CARD, ec=BORDER, lw=1.4, zorder=1)
    ax.text(6.1, 1.44, "串联组装（Foster-I 型局部等效电路）：所有支路首尾相接串联，无负元件条件更易满足",
            ha="center", va="center", fontsize=9.8, color=NAVY, fontweight="bold", zorder=5)
    ys = 0.72
    draw_node(ax, 0.65, ys, filled=False, r=0.08)
    ax.text(0.65, ys + 0.30, "A", ha="center", va="center", fontsize=10, color=NAVY, fontweight="bold", zorder=5)
    ax.plot([0.73, 1.15], [ys, ys], color=NAVY, lw=2.0, zorder=4)
    draw_box(ax, 1.15, ys - 0.32, 1.55, 0.64, r"$R_{\mathrm{ser}} + sL_{\mathrm{ser}}$", fc=BG, ec=SLATE, tc=NAVY, fontsize=9.2, bold=True, lw=1.5, zorder=4)
    ax.plot([2.70, 3.15], [ys, ys], color=NAVY, lw=2.0, zorder=4)
    draw_box(ax, 3.15, ys - 0.32, 2.25, 0.64, "多级 R||C 串联\n(c > 0 实极点)", fc=BLUE_BG, ec=BLUE, tc=BLUE, fontsize=8.8, bold=True, lw=1.5, zorder=4)
    ax.plot([5.40, 5.85], [ys, ys], color=NAVY, lw=2.0, zorder=4)
    draw_box(ax, 5.85, ys - 0.32, 2.35, 0.64, "多级 R||L 串联\n(c < 0 实极点转正)", fc=RED_BG, ec=RED, tc=RED, fontsize=8.8, bold=True, lw=1.5, zorder=4)
    ax.plot([8.20, 8.65], [ys, ys], color=NAVY, lw=2.0, zorder=4)
    draw_box(ax, 8.65, ys - 0.32, 2.35, 0.64, "多级 R||L||C 串联\n(共轭复极点对)", fc=GREEN_BG, ec=GREEN, tc=GREEN, fontsize=8.8, bold=True, lw=1.5, zorder=4)
    ax.plot([11.00, 11.55], [ys, ys], color=NAVY, lw=2.0, zorder=4)
    draw_node(ax, 11.55, ys, filled=False, r=0.08)
    ax.text(11.55, ys + 0.30, "B", ha="center", va="center", fontsize=10, color=NAVY, fontweight="bold", zorder=5)

    save_png(fig, "v2_16_z_series_synth.png")


# ---------------------------------------------------------------------------
# 17. Side-by-Side Circuit Schematic: Positive Series VF vs Murata Official .mod
# ---------------------------------------------------------------------------
def make_series_circuit_cmp():
    pos = json.loads((OUT / "cap_series_pos_results.json").read_text(encoding="utf-8"))
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.85))
    for ax in (ax1, ax2):
        ax.set_xlim(0, 6.2)
        ax.set_ylim(0, 5.4)
        ax.axis("off")

    def draw_series_panel(ax, title, sub, col, bg, vals, foot):
        draw_box(ax, 0.1, 0.12, 6.0, 5.15, "", fc=bg, ec=col, lw=1.6, zorder=1)
        ax.text(3.1, 4.96, title, ha="center", va="center", fontsize=10.5, color=col, fontweight="bold", zorder=5)
        ax.text(3.1, 4.60, sub, ha="center", va="center", fontsize=8.8, color=SLATE, zorder=5)

        # Row 1: P1 -> (C1 || R100) -> L2 -> R3 -> corner
        yr1 = 3.55
        draw_node(ax, 0.34, yr1, filled=False, r=0.08)
        ax.text(0.34, yr1 + 0.34, "P1", ha="center", va="center", fontsize=9.5, color=NAVY, fontweight="bold", zorder=5)
        ax.plot([0.42, 0.70], [yr1, yr1], color=NAVY, lw=1.8, zorder=4)
        # C1 || R100
        ax.plot([0.70, 0.70], [yr1 - 0.32, yr1 + 0.32], color=col, lw=1.7, zorder=4)
        ax.plot([2.06, 2.06], [yr1 - 0.32, yr1 + 0.32], color=col, lw=1.7, zorder=4)
        draw_capacitor_h(ax, 0.70, 2.06, yr1 + 0.32, vals["C1"], color=col, lw=1.7, gap=0.08, plate=0.14, label_dy=0.17, fontsize=8.0)
        draw_resistor_h(ax, 0.70, 2.06, yr1 - 0.32, vals["R100"], color=SLATE, lw=1.4, dy=0.08, label_dy=-0.22, fontsize=7.4)
        # L2 & R3
        draw_inductor_h(ax, 2.06, 3.72, yr1, vals["L2"], color=col, lw=1.7, r=0.09, n_loops=4, label_dy=0.20, fontsize=8.0)
        draw_resistor_h(ax, 3.72, 5.34, yr1, vals["R3"], color=col, lw=1.7, dy=0.11, label_dy=0.20, fontsize=8.0)
        ax.plot([5.34, 5.76, 5.76], [yr1, yr1, 1.82], color=NAVY, lw=1.8, zorder=4)

        # Row 2 (right-to-left snake): 7x RC -> 2x RL -> 3x RLC -> P2
        yr2 = 1.82
        ax.plot([5.76, 5.52], [yr2, yr2], color=NAVY, lw=1.8, zorder=4)
        draw_box(ax, 3.92, yr2 - 0.50, 1.60, 1.00, vals["RC"], fc=BG, ec=col, tc=NAVY, fontsize=7.9, lw=1.5, zorder=3)
        ax.plot([3.66, 3.92], [yr2, yr2], color=NAVY, lw=1.8, zorder=4)
        draw_box(ax, 2.22, yr2 - 0.50, 1.44, 1.00, vals["RL"], fc=BG, ec=col, tc=NAVY, fontsize=7.9, lw=1.5, zorder=3)
        ax.plot([1.96, 2.22], [yr2, yr2], color=NAVY, lw=1.8, zorder=4)
        draw_box(ax, 0.60, yr2 - 0.50, 1.36, 1.00, vals["RLC"], fc=BG, ec=col, tc=NAVY, fontsize=7.9, lw=1.5, zorder=3)
        ax.plot([0.60, 0.34], [yr2, yr2], color=NAVY, lw=1.8, zorder=4)
        draw_node(ax, 0.34, yr2, filled=False, r=0.08)
        ax.text(0.34, yr2 - 0.36, "P2", ha="center", va="center", fontsize=9.5, color=NAVY, fontweight="bold", zorder=5)

        ax.text(3.1, 0.48, foot, ha="center", va="center", fontsize=8.5, color=col, fontweight="bold", zorder=5)

    v_ours = {
        "C1": f"C1={pos['main_rc']['C']*1e9:.2f}nF",
        "R100": f"R100={pos['main_rc']['R']/1e9:.2f}GΩ",
        "L2": f"L2={pos['L_ser_h']*1e12:.1f}pH",
        "R3": f"R3={pos['R_ser_ohm']*1e3:.2f}mΩ",
        "RC": f"7 级 R||C (c>0)\n{pos['rc_stages'][0]['C']*1e6:.2f}µF/{pos['rc_stages'][0]['R']:.1f}Ω\n… {pos['rc_stages'][-1]['C']*1e6:.2f}µF/{pos['rc_stages'][-1]['R']*1e3:.1f}mΩ",
        "RL": f"2 级 R||L (c<0转正)\n{pos['rl_stages'][0]['L']*1e12:.2f}pH/{pos['rl_stages'][0]['R']:.3f}Ω\n{pos['rl_stages'][1]['L']*1e12:.2f}pH/{pos['rl_stages'][1]['R']*1e3:.1f}mΩ",
        "RLC": f"3 级 R||L||C\n{pos['rlc_stages'][0]['C']*1e9:.1f}nF/{pos['rlc_stages'][0]['L']*1e12:.2f}pH\n… {pos['rlc_stages'][-1]['C']*1e12:.2f}pF/{pos['rlc_stages'][-1]['L']*1e12:.2f}pH",
    }
    v_vend = {
        "C1": "C1=97.3nF",
        "R100": "R100=5.00GΩ",
        "L2": "L2=190pH",
        "R3": "R3=15.8mΩ",
        "RC": "7 级 R||C\n11.2µF/355Ω\n… 9.01µF/10.8mΩ",
        "RL": "2 级 R||L\n20.3pH/0.210Ω\n91.5pH/73.3mΩ",
        "RLC": "3 级 R||L||C\n411nF/20.4pH\n… 8.84pF/35.4pH",
    }

    draw_series_panel(
        ax1,
        "阻抗域 VF 全正串联电路（仅由 .s2p 反推）",
        "15 级串联支路（共 31 个元件，全部 R, L, C > 0）",
        GREEN, GREEN_BG, v_ours,
        "频域误差 0.00005 dB rms · 相对官方中位偏差 0.09%"
    )
    draw_series_panel(
        ax2,
        "Murata 官方 .mod 等效电路",
        "15 级串联支路（共 31 个元件，全部 R, L, C > 0）",
        BLUE, BLUE_BG, v_vend,
        "结构与元件值逐级一致（微小差异源于官方 3 位舍入）"
    )

    plt.tight_layout(w_pad=0.7)
    save_png(fig, "v2_17_series_circuit_cmp.png")


# ---------------------------------------------------------------------------
# 18. SI/PI Ecosystem Map: Where Rational Fitting / VF Is Used Everywhere
# ---------------------------------------------------------------------------
def make_sipi_ecosystem():
    fig, ax = plt.subplots(figsize=(11.6, 4.9))
    ax.set_xlim(0, 12.2)
    ax.set_ylim(0, 5.2)
    ax.axis("off")

    # Center hub
    cx, cy = 6.1, 2.6
    draw_box(ax, cx - 1.45, cy - 0.62, 2.90, 1.24, "", fc=NAVY, ec=RED, lw=2.2, zorder=5)
    ax.text(cx, cy + 0.16, "有理函数逼近", ha="center", va="center", fontsize=11.5, color=BG, fontweight="bold", zorder=6)
    ax.text(cx, cy - 0.24, "Vector Fitting / 极点-留数", ha="center", va="center", fontsize=9.2, color="#cbd5e1", zorder=6)

    # 6 surrounding SI/PI application cards (3 left, 3 right)
    cards = [
        # Left column
        (0.2, 3.65, 3.85, 1.32, "① 宽带 EM 扫频加速", "HFSS 插值扫频 / ADS AFS\n单频求解 15~30 点 → 有理插值全频段", BLUE, BLUE_BG, (4.05, 4.25), (4.65, 2.95)),
        (0.2, 1.95, 3.85, 1.32, "② SPICE 时域瞬态仿真", "递归卷积（Recursive Convolution）\n.sNp / .rfm 跑眼图与 SSN，O(1) 递推", RED, RED_BG, (4.05, 2.60), (4.65, 2.60)),
        (0.2, 0.25, 3.85, 1.32, "③ S 参数质量检查与修复", "无源性加强 / DC 外推 / 因果性检查\n防止瞬态发散与非因果前置振铃", PURPLE, PURPLE_BG, (4.05, 0.95), (4.65, 2.25)),
        # Right column
        (8.15, 3.65, 3.85, 1.32, "④ PDN 电源完整性联仿", "百端口 PDN 宏模型（Macromodel）\n联合非线性 VRM 与芯片开关电流源", GREEN, GREEN_BG, (8.15, 4.25), (7.55, 2.95)),
        (8.15, 1.95, 3.85, 1.32, "⑤ 器件与互连等效电路提取", "MLCC、磁珠、过孔、连接器、封装引脚\n直接生成分立 RLC / SPICE 子电路", AMBER, AMBER_BG, (8.15, 2.60), (7.55, 2.60)),
        (8.15, 0.25, 3.85, 1.32, "⑥ 频变损耗与色散建模", "趋肤效应 √s / 表面粗糙度 / 介质色散\n多级 RL/RC 逼近，送入时域或 FDTD", SLATE, CARD, (8.15, 0.95), (7.55, 2.25)),
    ]

    for x, y, w, h, title, desc, col, bg, p_card, p_hub in cards:
        draw_box(ax, x, y, w, h, "", fc=bg, ec=col, lw=1.6, zorder=3)
        ax.text(x + w / 2, y + h * 0.72, title, ha="center", va="center", fontsize=10.2, color=col, fontweight="bold", zorder=4)
        ax.text(x + w / 2, y + h * 0.30, desc, ha="center", va="center", fontsize=8.6, color=NAVY, linespacing=1.42, zorder=4)
        draw_arrow(ax, p_hub[0], p_hub[1], p_card[0], p_card[1], color=col, lw=1.8)

    save_png(fig, "v2_18_sipi_ecosystem.png")


def main():
    res = json.loads((OUT / "cap884_results.json").read_text(encoding="utf-8"))
    arr = np.load(OUT / "cap884_arrays.npz")

    print("Generating v2 static diagrams & data plots...")
    make_roadmap()
    make_lti_to_rational()
    make_vf_linearize()
    make_884_pi2port()
    make_884_rl_rlc()
    make_884_diff4port()
    make_cap_data_y(arr, res)
    make_cap_vf_fit(arr, res)
    make_cap_circuit_cmp(res)
    make_cap_ac_cmp(arr, res)
    make_cap_tran_cmp(arr, res)
    make_idem_pipeline()
    make_idem_passivity_order()
    make_series_pos_match()
    make_z_t2port()
    make_z_series_synth()
    make_series_circuit_cmp()
    make_sipi_ecosystem()

    print("Generating v2 animated GIFs...")
    make_anim_splane()
    make_anim_vf_iter(res)
    make_anim_884_assembly()
    print("All visuals generated in", FIG)


if __name__ == "__main__":
    main()
