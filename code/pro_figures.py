"""Dependency-free inline SVG figures for the S-parameter / VF deck.

The module is intentionally self-contained: no file I/O, image assets, or
third-party packages are required.  Public functions return SVG strings only.
"""

from __future__ import annotations

import html
import math


__all__ = [
    "svg_roadmap",
    "svg_lti_flow",
    "svg_vf_flow",
    "svg_pi_network",
    "svg_rl_rlc",
    "svg_diff4port",
    "svg_z_t_network",
    "svg_z_series",
    "svg_cap_circuit_compare",
    "svg_series_circuit_compare",
    "svg_idem_pipeline",
    "svg_ecosystem",
    "svg_pdn_cosim",
    "svg_rfm_statespace",
]

PAPER = "#FBFAF7"
INK = "#0F172A"
RED = "#C81E1E"
MUTED = "#667085"
RULE = "#D9D6CF"
FAINT = "#EFEBE4"
COBALT = "#2457A6"
TEAL = "#167D73"
FONT = "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, Arial, sans-serif"
MONO = "Consolas, Cascadia Mono, Microsoft YaHei, monospace"


def _n(value: float) -> str:
    """Format a coordinate without noisy trailing zeroes."""
    if abs(value) < 0.0005:
        value = 0.0
    return f"{value:.3f}".rstrip("0").rstrip(".")


def _node(tag: str, content: str | None = None, **attrs: object) -> str:
    pairs = []
    for key, value in attrs.items():
        if value is None:
            continue
        key = key.rstrip("_").replace("_", "-")
        if isinstance(value, (int, float)):
            value = _n(float(value))
        pairs.append(f"{key}='{html.escape(str(value), quote=True)}'")
    joined = " ".join(pairs)
    if content is None:
        return f"<{tag} {joined}/>"
    return f"<{tag} {joined}>{content}</{tag}>"


class _SVG:
    def __init__(self, title: str, height: int = 500) -> None:
        self.title = title
        self.width = 1400
        self.height = height
        self.parts: list[str] = []
        self.rect(0, 0, self.width, self.height, fill=PAPER)

    def raw(self, markup: str) -> None:
        self.parts.append(markup)

    def line(
        self, x1: float, y1: float, x2: float, y2: float,
        stroke: str = INK, width: float = 1.5, dash: str | None = None,
        opacity: float | None = None,
    ) -> None:
        self.parts.append(_node(
            "line", x1=x1, y1=y1, x2=x2, y2=y2, stroke=stroke,
            stroke_width=width, stroke_dasharray=dash, opacity=opacity,
            stroke_linecap="round",
        ))

    def rect(
        self, x: float, y: float, w: float, h: float,
        fill: str = "none", stroke: str | None = None, width: float = 1.2,
        rx: float = 0, opacity: float | None = None,
    ) -> None:
        self.parts.append(_node(
            "rect", x=x, y=y, width=w, height=h, rx=rx, fill=fill,
            stroke=stroke, stroke_width=width if stroke else None,
            opacity=opacity,
        ))

    def circle(
        self, x: float, y: float, r: float, fill: str = PAPER,
        stroke: str | None = INK, width: float = 1.5,
    ) -> None:
        self.parts.append(_node(
            "circle", cx=x, cy=y, r=r, fill=fill, stroke=stroke,
            stroke_width=width if stroke else None,
        ))

    def path(
        self, d: str, stroke: str = INK, width: float = 1.5,
        fill: str = "none", transform: str | None = None,
        dash: str | None = None,
    ) -> None:
        self.parts.append(_node(
            "path", d=d, fill=fill, stroke=stroke, stroke_width=width,
            stroke_linecap="round", stroke_linejoin="round",
            transform=transform, stroke_dasharray=dash,
        ))

    def polygon(
        self, points: list[tuple[float, float]], fill: str = INK,
        stroke: str | None = None, width: float = 1,
    ) -> None:
        value = " ".join(f"{_n(x)},{_n(y)}" for x, y in points)
        self.parts.append(_node(
            "polygon", points=value, fill=fill, stroke=stroke,
            stroke_width=width if stroke else None,
        ))

    def text(
        self, x: float, y: float, value: str, size: float = 18,
        fill: str = INK, weight: int | str = 400,
        anchor: str = "start", mono: bool = False,
        tracking: float | None = None, style: str | None = None,
        transform: str | None = None,
    ) -> None:
        self.parts.append(_node(
            "text", html.escape(str(value)), x=x, y=y, fill=fill,
            font_size=size, font_weight=weight, text_anchor=anchor,
            font_family=MONO if mono else None,
            letter_spacing=tracking, style=style, transform=transform,
        ))

    def lines(
        self, x: float, y: float, values: list[str], size: float = 18,
        leading: float = 28, fill: str = INK, weight: int | str = 400,
        anchor: str = "start", mono: bool = False,
    ) -> None:
        for index, value in enumerate(values):
            self.text(
                x, y + index * leading, value, size=size, fill=fill,
                weight=weight, anchor=anchor, mono=mono,
            )

    def finish(self) -> str:
        label = html.escape(self.title, quote=True)
        title = html.escape(self.title)
        body = "".join(self.parts)
        return (
            f"<svg xmlns='http://www.w3.org/2000/svg' "
            f"viewBox='0 0 {self.width} {self.height}' class='pro-svg' "
            f"role='img' aria-label='{label}' preserveAspectRatio='xMidYMid meet' "
            f"style='display:block;width:100%;height:auto' "
            f"font-family='{html.escape(FONT, quote=True)}' color='{INK}'>"
            f"<title>{title}</title>{body}</svg>"
        )


def _arrow(
    s: _SVG, x1: float, y1: float, x2: float, y2: float,
    color: str = INK, width: float = 1.5, head: float = 9,
) -> None:
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy)
    if length == 0:
        return
    ux, uy = dx / length, dy / length
    bx, by = x2 - ux * head, y2 - uy * head
    nx, ny = -uy * head * 0.45, ux * head * 0.45
    s.line(x1, y1, bx, by, stroke=color, width=width)
    s.polygon([(x2, y2), (bx + nx, by + ny), (bx - nx, by - ny)], fill=color)


def _eyebrow(s: _SVG, value: str, x: float = 48, y: float = 42) -> None:
    s.rect(x, y - 13, 28, 3, fill=RED)
    s.text(x + 40, y - 7, value, size=12, fill=MUTED, weight=600, tracking=1.5)


def _terminal(s: _SVG, x: float, y: float, color: str = INK) -> None:
    s.circle(x, y, 6, fill=PAPER, stroke=color, width=1.8)


def _junction(s: _SVG, x: float, y: float, color: str = INK) -> None:
    s.circle(x, y, 4.2, fill=color, stroke=None)


def _ground(s: _SVG, x: float, y: float, color: str = INK) -> None:
    s.line(x, y, x, y + 12, stroke=color, width=1.6)
    s.line(x - 15, y + 12, x + 15, y + 12, stroke=color, width=1.6)
    s.line(x - 10, y + 18, x + 10, y + 18, stroke=color, width=1.6)
    s.line(x - 4, y + 24, x + 4, y + 24, stroke=color, width=1.6)


def _resistor_h(
    s: _SVG, x1: float, x2: float, y: float, label: str | None = None,
    color: str = INK, label_dy: float = -23, size: float = 15,
) -> None:
    body = min(72, max(42, (x2 - x1) * 0.52))
    left, right = (x1 + x2 - body) / 2, (x1 + x2 + body) / 2
    s.line(x1, y, left, y, stroke=color, width=1.8)
    s.line(right, y, x2, y, stroke=color, width=1.8)
    s.rect(left, y - 12, body, 24, fill=PAPER, stroke=color, width=1.8)
    if label:
        s.text((x1 + x2) / 2, y + label_dy, label, size=size, fill=color,
               weight=600, anchor="middle", mono=True)


def _resistor_v(
    s: _SVG, x: float, y1: float, y2: float, label: str | None = None,
    color: str = INK, side: int = 1, size: float = 15,
) -> None:
    body = min(64, max(40, (y2 - y1) * 0.48))
    top, bottom = (y1 + y2 - body) / 2, (y1 + y2 + body) / 2
    s.line(x, y1, x, top, stroke=color, width=1.8)
    s.line(x, bottom, x, y2, stroke=color, width=1.8)
    s.rect(x - 12, top, 24, body, fill=PAPER, stroke=color, width=1.8)
    if label:
        anchor = "start" if side > 0 else "end"
        s.text(x + side * 22, (y1 + y2) / 2 + 5, label, size=size,
               fill=color, weight=600, anchor=anchor, mono=True)


def _capacitor_h(
    s: _SVG, x1: float, x2: float, y: float, label: str | None = None,
    color: str = INK, label_dy: float = -26, size: float = 15,
) -> None:
    mid = (x1 + x2) / 2
    s.line(x1, y, mid - 7, y, stroke=color, width=1.8)
    s.line(mid + 7, y, x2, y, stroke=color, width=1.8)
    s.line(mid - 7, y - 18, mid - 7, y + 18, stroke=color, width=2.4)
    s.line(mid + 7, y - 18, mid + 7, y + 18, stroke=color, width=2.4)
    if label:
        s.text(mid, y + label_dy, label, size=size, fill=color,
               weight=600, anchor="middle", mono=True)


def _capacitor_v(
    s: _SVG, x: float, y1: float, y2: float, label: str | None = None,
    color: str = INK, side: int = 1, size: float = 15,
) -> None:
    mid = (y1 + y2) / 2
    s.line(x, y1, x, mid - 7, stroke=color, width=1.8)
    s.line(x, mid + 7, x, y2, stroke=color, width=1.8)
    s.line(x - 18, mid - 7, x + 18, mid - 7, stroke=color, width=2.4)
    s.line(x - 18, mid + 7, x + 18, mid + 7, stroke=color, width=2.4)
    if label:
        anchor = "start" if side > 0 else "end"
        s.text(x + side * 26, mid + 5, label, size=size, fill=color,
               weight=600, anchor=anchor, mono=True)


def _coil(length: float) -> tuple[str, float]:
    radius = length / 8
    commands = [f"M {_n(-length / 2)} 0"]
    for _ in range(4):
        commands.append(f"a {_n(radius)} {_n(radius)} 0 0 1 {_n(2 * radius)} 0")
    return " ".join(commands), radius


def _inductor_h(
    s: _SVG, x1: float, x2: float, y: float, label: str | None = None,
    color: str = INK, label_dy: float = -27, size: float = 15,
) -> None:
    length = min(72, max(48, (x2 - x1) * 0.48))
    mid = (x1 + x2) / 2
    d, _ = _coil(length)
    s.line(x1, y, mid - length / 2, y, stroke=color, width=1.8)
    s.path(d, stroke=color, width=1.8,
           transform=f"translate({_n(mid)} {_n(y)})")
    s.line(mid + length / 2, y, x2, y, stroke=color, width=1.8)
    if label:
        s.text(mid, y + label_dy, label, size=size, fill=color,
               weight=600, anchor="middle", mono=True)


def _inductor_v(
    s: _SVG, x: float, y1: float, y2: float, label: str | None = None,
    color: str = INK, side: int = 1, size: float = 15,
) -> None:
    length = min(72, max(48, (y2 - y1) * 0.48))
    mid = (y1 + y2) / 2
    d, _ = _coil(length)
    s.line(x, y1, x, mid - length / 2, stroke=color, width=1.8)
    s.path(d, stroke=color, width=1.8,
           transform=f"translate({_n(x)} {_n(mid)}) rotate(90)")
    s.line(x, mid + length / 2, x, y2, stroke=color, width=1.8)
    if label:
        anchor = "start" if side > 0 else "end"
        s.text(x + side * 25, mid + 5, label, size=size, fill=color,
               weight=600, anchor=anchor, mono=True)


def _box_h(
    s: _SVG, x1: float, x2: float, y: float, label: str,
    color: str = INK, h: float = 48, size: float = 19,
) -> None:
    body = min(118, max(76, (x2 - x1) * 0.5))
    left, right = (x1 + x2 - body) / 2, (x1 + x2 + body) / 2
    s.line(x1, y, left, y, stroke=color, width=1.8)
    s.line(right, y, x2, y, stroke=color, width=1.8)
    s.rect(left, y - h / 2, body, h, fill=PAPER, stroke=color, width=1.6, rx=3)
    s.text((x1 + x2) / 2, y + 6, label, size=size, fill=color,
           weight=600, anchor="middle", mono=True)


def _box_v(
    s: _SVG, x: float, y1: float, y2: float, label: str,
    color: str = INK, w: float = 52, size: float = 19,
) -> None:
    body = min(94, max(62, (y2 - y1) * 0.45))
    top, bottom = (y1 + y2 - body) / 2, (y1 + y2 + body) / 2
    s.line(x, y1, x, top, stroke=color, width=1.8)
    s.line(x, bottom, x, y2, stroke=color, width=1.8)
    s.rect(x - w / 2, top, w, body, fill=PAPER, stroke=color, width=1.6, rx=3)
    s.text(x, (y1 + y2) / 2 + 6, label, size=size, fill=color,
           weight=600, anchor="middle", mono=True)


def _parallel_rc(
    s: _SVG, x1: float, x2: float, y: float, kind: str,
    color: str = INK, gap: float = 62,
) -> None:
    left, right = x1 + 28, x2 - 28
    s.line(x1, y, left, y, stroke=color, width=1.7)
    s.line(right, y, x2, y, stroke=color, width=1.7)
    s.line(left, y - gap / 2, left, y + gap / 2, stroke=color, width=1.7)
    s.line(right, y - gap / 2, right, y + gap / 2, stroke=color, width=1.7)
    _resistor_h(s, left, right, y - gap / 2, "R", color, -20, 14)
    if kind == "RC":
        _capacitor_h(s, left, right, y + gap / 2, "C", color, 35, 14)
    else:
        _inductor_h(s, left, right, y + gap / 2, "L", color, 36, 14)
    _junction(s, left, y, color)
    _junction(s, right, y, color)


def svg_roadmap() -> str:
    """Five-part editorial route from LTI equations to macromodels."""
    s = _SVG("分享路线：从 LTI 方程到 SPICE 网表")
    _eyebrow(s, "SHARING ROUTE · LTI → SPICE")
    s.text(48, 92, "物理电路、数学模型与等效电路之间的转换链路", size=25, weight=650)
    s.text(1352, 88, "组内交流 · 本地复现", size=14, fill=MUTED, anchor="end")

    items = [
        ("01", "模型出发点", "LTI 系统 → 有理函数",
         ["微分方程 · 拉氏变换", "极点—留数部分分式"]),
        ("02", "拟合方法", "Vector Fitting",
         ["σ(s) 线性化求极点", "特征值迭代 · 稳定翻转"]),
        ("03", "电路综合", "极点—留数 → R / L / C",
         ["S→Y · Π 型拓扑", "逐项综合 · 并联组装"]),
        ("04", "电容算例", "Murata .s2p 实测对照",
         ["12 条并联支路", "频域 / 时域对照官方 .mod"]),
        ("05", "多端口扩展", "大 S 参数与 IdEM",
         ["差分 4 端口 → 163 端口", "共享极点 · 无源性加强"]),
    ]
    x0, col = 48, 260
    yline = 172
    s.line(x0, yline, x0 + col * 5 - 20, yline, stroke=RULE, width=1.2)
    for i, (num, kicker, title, notes) in enumerate(items):
        x = x0 + i * col
        if i:
            s.line(x - 18, 142, x - 18, 390, stroke=RULE, width=1)
        s.circle(x + 10, yline, 6, fill=RED, stroke=None)
        s.text(x, 143, num, size=14, fill=RED, weight=700, mono=True, tracking=1)
        s.text(x, 218, kicker, size=15, fill=MUTED, weight=600)
        title_size = 16 if len(title) > 19 else (18 if len(title) > 14 else 20)
        s.text(x, 259, title, size=title_size, weight=650)
        s.line(x, 282, x + 208, 282, stroke=RULE, width=1)
        s.lines(x, 322, notes, size=16, leading=34, fill=MUTED)
        if i < len(items) - 1:
            _arrow(s, x + 218, yline, x + col - 28, yline, color=RED, width=1.3, head=7)
    s.line(48, 420, 1352, 420, stroke=INK, width=1.2)
    s.text(48, 458, "物理电路", size=17, weight=650)
    _arrow(s, 150, 451, 238, 451, color=RED, width=1.4)
    s.text(260, 458, "数学有理函数", size=17, weight=650)
    _arrow(s, 398, 451, 486, 451, color=RED, width=1.4)
    s.text(508, 458, "SPICE 等效电路", size=17, weight=650)
    s.text(1352, 458, "从方程出发，以端口特性核对结果", size=15, fill=MUTED, anchor="end")
    return s.finish()


def svg_lti_flow() -> str:
    """LTI differential equations to a pole-residue rational function."""
    s = _SVG("LTI 电路到极点—留数表达式")
    _eyebrow(s, "MODEL ORIGIN · LTI / LAPLACE / PARTIAL FRACTION")
    xs = [48, 385, 722, 1059]
    widths = [285, 285, 285, 293]
    for i in range(1, 4):
        s.line(xs[i] - 28, 94, xs[i] - 28, 420, stroke=RULE, width=1)
    headings = [
        ("01", "集总 LTI 电路"),
        ("02", "常系数微分方程"),
        ("03", "有理传递函数"),
        ("04", "极点—留数形式"),
    ]
    for x, (num, heading) in zip(xs, headings):
        s.text(x, 103, num, size=13, fill=RED, weight=700, mono=True)
        s.text(x + 36, 103, heading, size=18, weight=650)

    _resistor_h(s, 74, 166, 212, "R", INK)
    _inductor_h(s, 166, 258, 212, "L", INK)
    _capacitor_h(s, 258, 334, 212, "C", INK)
    s.lines(86, 292, ["u = R·i", "u = L·di/dt", "i = C·du/dt"],
            size=17, leading=32, mono=True)
    s.text(86, 407, "线性 · 参数不随时间变化", size=14, fill=MUTED)

    s.lines(405, 189, [
        "aₙ dⁿy/dtⁿ + ⋯ + a₀y",
        "=",
        "bₘ dᵐx/dtᵐ + ⋯ + b₀x",
    ], size=19, leading=48, mono=True)
    s.text(405, 363, "KCL / KVL 联立", size=16, weight=600)
    s.text(405, 395, "时域：输入与输出由微分方程约束", size=14, fill=MUTED)

    s.text(750, 185, "H(s) = Y(s) / X(s)", size=21, weight=600, mono=True)
    s.text(750, 238, "      bₘsᵐ + ⋯ + b₀", size=18, mono=True)
    s.text(750, 270, "    = ─────────────────", size=18, mono=True)
    s.text(750, 302, "      aₙsⁿ + ⋯ + a₀", size=18, mono=True)
    s.text(750, 363, "零初始状态 · d/dt → s", size=16, fill=RED, weight=600)
    s.text(750, 395, "两个 s 的多项式之比", size=14, fill=MUTED)

    s.text(1080, 194, "H(s) =", size=21, mono=True)
    s.text(1080, 239, "Σₖ₌₁ᴺ  cₖ / (s − aₖ)", size=20, mono=True)
    s.text(1080, 282, "+ d + s·e", size=21, mono=True)
    s.text(1080, 352, "每一项对应独立动态模式", size=16, weight=600)
    s.text(1080, 386, "也为后续支路综合提供入口", size=14, fill=MUTED)

    _arrow(s, 336, 151, 366, 151, color=RED, width=1.4, head=7)
    _arrow(s, 673, 151, 703, 151, color=RED, width=1.4, head=7)
    _arrow(s, 1010, 151, 1040, 151, color=RED, width=1.4, head=7)
    s.text(351, 134, "联立", size=12, fill=MUTED, anchor="middle")
    s.text(688, 134, "拉氏", size=12, fill=MUTED, anchor="middle")
    s.text(1025, 134, "展开", size=12, fill=MUTED, anchor="middle")
    s.line(48, 441, 1352, 441, stroke=RULE, width=1)
    s.text(700, 474, "LTI 微分方程在 s 域对应有理函数；部分分式揭示其动态模式。",
           size=16, fill=MUTED, anchor="middle")
    return s.finish()


def svg_vf_flow() -> str:
    """Vector Fitting pole relocation followed by the final residue solve."""
    s = _SVG("Vector Fitting：迭代极点重定位与留数求解")
    _eyebrow(s, "VECTOR FITTING · POLE RELOCATION")
    s.text(48, 91, "以辅助函数 σ(s) 将极点求解转化为迭代线性问题", size=24, weight=650)

    xs = [48, 374, 700, 1026]
    titles = [
        ("01", "给定初始极点"),
        ("02", "乘 σ(s)，解线性 LS"),
        ("03", "由 σ(s) 零点更新"),
        ("04", "稳定性翻转"),
    ]
    for i, (x, (num, title)) in enumerate(zip(xs, titles)):
        if i:
            s.line(x - 22, 119, x - 22, 321, stroke=RULE, width=1)
        s.text(x, 137, num, size=13, fill=RED, weight=700, mono=True)
        s.text(x + 34, 137, title, size=17, weight=650)
        if i < 3:
            _arrow(s, x + 265, 224, x + 302, 224, color=RED, width=1.3, head=7)

    s.text(48, 194, "ã₁, ã₂, …, ã_N", size=22, mono=True)
    s.text(48, 238, "σ(s) = 1 + Σ c̃ₖ/(s − ãₖ)", size=17, mono=True)
    s.text(48, 281, "初始极点位于已知分母", size=14, fill=MUTED)

    s.lines(374, 182, [
        "Σ cₖ/(s − ãₖ) + d + se",
        "− (Σ c̃ₖ/(s − ãₖ))H(s) = H(s)",
    ], size=14, leading=34, mono=True)
    s.text(374, 263, "未知数位于分子", size=16, weight=600)
    s.text(374, 295, "构造并求解 Ax = b", size=15, fill=MUTED, mono=True)

    s.text(700, 192, "a_new = eig(A − b c̃ᵀ)", size=19, mono=True)
    s.text(700, 240, "消去猜想极点后", size=15, fill=MUTED)
    s.text(700, 273, "σ(s) 的零点成为新极点", size=16, weight=600)

    s.text(1026, 190, "Re(a) > 0", size=21, mono=True)
    _arrow(s, 1040, 222, 1170, 222, color=RED, width=1.5)
    s.text(1190, 228, "实部取反", size=16, fill=RED, weight=650)
    s.text(1026, 276, "使极点回到左半平面", size=15, fill=MUTED)

    s.path("M 1150 318 L 1150 353 L 174 353 L 174 324",
           stroke=RULE, width=1.3)
    _arrow(s, 174, 353, 174, 322, color=RED, width=1.3, head=7)
    s.rect(476, 337, 356, 29, fill=PAPER)
    s.text(654, 358, "未收敛：以新极点替换 ãₖ，继续迭代", size=14,
           fill=MUTED, anchor="middle")

    s.line(48, 390, 1352, 390, stroke=INK, width=1.1)
    s.text(48, 425, "极点收敛后", size=14, fill=RED, weight=700)
    s.text(178, 425, "固定极点，再解一次线性最小二乘", size=18, weight=650)
    s.text(178, 458, "Σ cₖ/(sᵢ − aₖ) + d + sᵢe ≈ H(sᵢ)", size=16, fill=MUTED, mono=True)
    _arrow(s, 730, 435, 838, 435, color=RED, width=1.4)
    s.text(876, 428, "输出最终参数", size=14, fill=MUTED)
    s.text(876, 461, "{aₖ, cₖ}, d, e", size=23, weight=650, mono=True)
    return s.finish()


def svg_pi_network() -> str:
    """Two-port pi topology and the Y-matrix branch mapping."""
    s = _SVG("二端口 Π 型拓扑与支路导纳映射")
    _eyebrow(s, "PATH A · Y PARAMETERS / Π NETWORK")
    s.text(48, 86, "二端口 Π 型等效电路", size=23, weight=650)
    s.text(48, 113, "Π 型拓扑 · 式 (3)", size=13, fill=MUTED)

    top, bottom = 188, 390
    left, right = 240, 560
    s.line(70, top, left, top, width=1.8)
    s.line(right, top, 690, top, width=1.8)
    s.line(70, bottom, 690, bottom, width=1.8)
    s.line(left, top, left, bottom, width=1.8)
    s.line(right, top, right, bottom, width=1.8)
    _box_h(s, left, right, top, "Y_B", RED, h=52, size=20)
    _box_v(s, left, top, bottom, "Y_A", COBALT, w=56, size=20)
    _box_v(s, right, top, bottom, "Y_C", COBALT, w=56, size=20)
    for x, y in [(left, top), (left, bottom), (right, top), (right, bottom)]:
        _junction(s, x, y)
    for x, y in [(70, top), (70, bottom), (690, top), (690, bottom)]:
        _terminal(s, x, y)
    _ground(s, 400, bottom)
    _arrow(s, 102, 144, 184, 144, color=COBALT, width=1.6, head=8)
    s.text(95, 133, "I₁", size=17, fill=COBALT, weight=600, mono=True)
    _arrow(s, 664, 144, 582, 144, color=COBALT, width=1.6, head=8)
    s.text(645, 133, "I₂", size=17, fill=COBALT, weight=600, mono=True)
    s.lines(92, 245, ["+", "U₁", "−"], size=17, leading=55, mono=True)
    s.lines(646, 245, ["+", "U₂", "−"], size=17, leading=55, mono=True)

    x = 790
    s.text(x, 100, "S 参数 → Y 矩阵 → Π 型支路导纳", size=21, weight=650)
    s.text(x, 145, "Y = Z₀⁻¹(I + S)⁻¹(I − S)", size=19, mono=True)
    s.line(x, 174, 1352, 174, stroke=RULE, width=1)
    s.text(x, 207, "二端口 Y 参数定义", size=14, fill=MUTED, weight=600)
    s.text(x, 241, "I₁ = Y₁₁U₁ + Y₁₂U₂", size=18, mono=True)
    s.text(x, 274, "I₂ = Y₂₁U₁ + Y₂₂U₂", size=18, mono=True)
    s.text(x, 315, "互易网络：Y₁₂ = Y₂₁", size=15, fill=MUTED)
    s.rect(x, 340, 4, 88, fill=RED)
    s.text(x + 24, 363, "对照 KCL 系数", size=14, fill=RED, weight=650)
    s.text(x + 24, 397, "Y_A = Y₁₁ + Y₁₂", size=18, mono=True)
    s.text(x + 250, 397, "Y_C = Y₂₂ + Y₁₂", size=18, mono=True)
    s.text(x + 24, 430, "Y_B = −Y₁₂", size=18, fill=RED, weight=650, mono=True)
    s.line(48, 448, 720, 448, stroke=RULE, width=1)
    s.text(48, 477, "先确定支路导纳，再对每一条支路分别进行有理拟合。",
           size=15, fill=MUTED)
    return s.finish()


def svg_rl_rlc() -> str:
    """Real-pole RL and conjugate-pair four-element RLC branches."""
    s = _SVG("实极点与共轭复极点对的导纳支路综合")
    _eyebrow(s, "PATH A · BRANCH SYNTHESIS")
    s.line(686, 77, 686, 442, stroke=RULE, width=1)
    s.text(48, 102, "实极点 → R–L 串联", size=22, weight=650)
    s.text(48, 130, "实极点映射 · 式 (10)", size=13, fill=MUTED)
    s.text(724, 102, "共轭复极点对 → 四元件 RLC", size=22, weight=650)
    s.text(724, 130, "共轭对映射 · 式 (13)", size=13, fill=MUTED)

    s.text(74, 179, "Y_r(s) = cₖ/(s − aₖ) = 1/(R + sL)", size=20, mono=True)
    _terminal(s, 70, 260)
    _resistor_h(s, 70, 310, 260, "R", COBALT)
    _inductor_h(s, 310, 590, 260, "L", COBALT)
    _terminal(s, 630, 260)
    s.line(590, 260, 630, 260, stroke=COBALT, width=1.8)
    s.text(74, 352, "分子分母同除 cₖ，与串联 RL 导纳对照", size=15, fill=MUTED)
    s.rect(74, 379, 4, 55, fill=RED)
    s.text(100, 405, "L = 1/cₖ", size=23, weight=650, mono=True)
    s.text(330, 405, "R = −aₖ/cₖ", size=23, weight=650, mono=True)
    s.text(100, 437, "每个实极点对应一条独立支路", size=14, fill=MUTED)

    s.text(742, 165, "Y_RLC(s) = c₁/(s−a₁) + c₂/(s−a₂)", size=17, mono=True)
    s.text(742, 194, "         = 1 / [R₁+sL₁+R₂/(1+sR₂C₁)]", size=16, mono=True)
    _terminal(s, 730, 267)
    _resistor_h(s, 730, 900, 267, "R₁", RED)
    _inductor_h(s, 900, 1050, 267, "L₁", RED)
    left, right = 1080, 1300
    s.line(1050, 267, left, 267, stroke=RED, width=1.8)
    s.line(right, 267, 1340, 267, stroke=RED, width=1.8)
    s.line(left, 217, left, 327, stroke=RED, width=1.8)
    s.line(right, 217, right, 327, stroke=RED, width=1.8)
    _resistor_h(s, left, right, 217, "R₂", RED)
    _capacitor_h(s, left, right, 327, "C₁", RED, label_dy=38)
    _junction(s, left, 267, RED)
    _junction(s, right, 267, RED)
    _terminal(s, 1340, 267)
    s.text(742, 400, "R₁–L₁ 与 (R₂ ∥ C₁) 串联", size=17, weight=650)
    s.text(742, 433, "4 个实自由度 ↔ 4 个元件 · 精确解析对应", size=15, fill=MUTED)
    s.line(48, 461, 1352, 461, stroke=RULE, width=1)
    s.text(700, 486, "拟合对象为导纳：各部分分式对应支路最终并联。",
           size=14, fill=MUTED, anchor="middle")
    return s.finish()


def svg_diff4port() -> str:
    """Four-port differential via with four shunt and six coupling branches."""
    s = _SVG("四端口差分过孔的十条支路导纳")
    _eyebrow(s, "PATH A · FOUR-PORT DIFFERENTIAL VIA")
    s.text(48, 70, "差分对过孔：4 条对地支路 + 6 条端口间耦合支路", size=22, weight=650)
    s.text(48, 96, "四端口拓扑 · 式 (6)", size=13, fill=MUTED)

    p = {1: (230, 225), 2: (230, 350), 3: (590, 225), 4: (590, 350)}
    # External port leads.
    for port, (x, y) in p.items():
        tx = 62 if port in (1, 2) else 758
        s.line(tx, y, x, y, width=1.7)
        _terminal(s, tx, y)
        _junction(s, x, y)
        s.text(tx, y - 20, f"Port {port}", size=15, weight=650,
               anchor="start" if port in (1, 2) else "end", mono=True)
    # Six coupling branches; the diagonals cross without a junction.
    s.line(*p[1], *p[3], stroke=RED, width=1.8)
    s.line(*p[2], *p[4], stroke=RED, width=1.8)
    s.line(*p[1], *p[2], stroke=INK, width=1.6)
    s.line(*p[3], *p[4], stroke=INK, width=1.6)
    s.line(*p[1], *p[4], stroke=COBALT, width=1.6)
    s.line(*p[2], *p[3], stroke=COBALT, width=1.6)
    # Four shunt branches and their ground symbols.
    _box_v(s, 230, 105, 225, "Y_A", COBALT, w=48, size=17)
    _ground(s, 230, 105, COBALT)
    _box_v(s, 230, 350, 445, "Y_B", COBALT, w=48, size=17)
    _ground(s, 230, 445, COBALT)
    _box_v(s, 590, 105, 225, "Y_C", COBALT, w=48, size=17)
    _ground(s, 590, 105, COBALT)
    _box_v(s, 590, 350, 445, "Y_D", COBALT, w=48, size=17)
    _ground(s, 590, 445, COBALT)
    for x, y in p.values():
        _junction(s, x, y)

    labels = [
        (410, 206, "Y_H"), (410, 338, "Y_F"),
        (230, 288, "Y_E"), (590, 288, "Y_G"),
        (318, 251, "Y_I"), (318, 320, "Y_J"),
    ]
    for x, y, label in labels:
        s.rect(x - 25, y - 15, 50, 25, fill=PAPER)
        s.text(x, y + 5, label, size=16,
               fill=RED if label in ("Y_H", "Y_F") else COBALT,
               weight=650, anchor="middle", mono=True)

    x = 850
    s.text(x, 111, "每条支路导纳分别拟合与综合", size=20, weight=650)
    s.text(x, 142, "互易网络：Y_ij = Y_ji", size=14, fill=MUTED, mono=True)
    s.text(x, 182, "对地支路 · 每端口总对地导纳", size=14, fill=COBALT, weight=650)
    s.lines(x, 214, [
        "Y_A = Y₁₁ + Y₁₂ + Y₁₃ + Y₁₄",
        "Y_B = Y₂₁ + Y₂₂ + Y₂₃ + Y₂₄",
        "Y_C = Y₃₁ + Y₃₂ + Y₃₃ + Y₃₄",
        "Y_D = Y₄₁ + Y₄₂ + Y₄₃ + Y₄₄",
    ], size=16, leading=29, mono=True)
    s.line(x, 331, 1352, 331, stroke=RULE, width=1)
    s.text(x, 361, "端口间互耦支路", size=14, fill=RED, weight=650)
    s.lines(x, 392, [
        "Y_E = −Y₁₂（近端）    Y_G = −Y₃₄（远端）",
        "Y_H = −Y₁₃（直通 1）  Y_F = −Y₂₄（直通 2）",
        "Y_I = −Y₁₄（交叉 1）  Y_J = −Y₂₃（交叉 2）",
    ], size=15, leading=31, mono=True)
    s.text(x, 486, "10 个局部电路按同一拓扑连接，保留端口间耦合信息。",
           size=13, fill=MUTED)
    return s.finish()


def svg_z_t_network() -> str:
    """Dual two-port T topology and the series-device special case."""
    s = _SVG("二端口 T 型拓扑与 Zser 串联器件特例")
    _eyebrow(s, "PATH B · Z PARAMETERS / T NETWORK")
    s.text(48, 86, "对偶拓扑：二端口 T 型等效电路", size=23, weight=650)
    s.text(48, 113, "阻抗相加对应支路串联", size=13, fill=MUTED)

    top, bottom, mid = 190, 375, 400
    s.line(70, top, 160, top, width=1.8)
    _box_h(s, 160, 350, top, "Z_A", TEAL, h=52, size=20)
    s.line(350, top, mid, top, width=1.8)
    s.line(mid, top, 450, top, width=1.8)
    _box_h(s, 450, 640, top, "Z_C", TEAL, h=52, size=20)
    s.line(640, top, 690, top, width=1.8)
    s.line(mid, top, mid, bottom, width=1.8)
    _box_v(s, mid, top, bottom, "Z_B", TEAL, w=56, size=20)
    s.line(70, bottom, 690, bottom, width=1.8)
    for x, y in [(70, top), (70, bottom), (690, top), (690, bottom)]:
        _terminal(s, x, y)
    for x, y in [(mid, top), (mid, bottom)]:
        _junction(s, x, y)
    _ground(s, mid, bottom)
    _arrow(s, 100, 146, 182, 146, color=TEAL, width=1.6, head=8)
    s.text(94, 135, "I₁", size=17, fill=TEAL, weight=600, mono=True)
    _arrow(s, 664, 146, 582, 146, color=TEAL, width=1.6, head=8)
    s.text(645, 135, "I₂", size=17, fill=TEAL, weight=600, mono=True)
    s.lines(92, 245, ["+", "U₁", "−"], size=17, leading=48, mono=True)
    s.lines(646, 245, ["+", "U₂", "−"], size=17, leading=48, mono=True)

    x = 790
    s.text(x, 100, "Z 参数与 T 型支路阻抗", size=21, weight=650)
    s.text(x, 143, "Z = Z₀(I + S)(I − S)⁻¹", size=19, mono=True)
    s.line(x, 172, 1352, 172, stroke=RULE, width=1)
    s.text(x, 205, "二端口 Z 参数定义", size=14, fill=MUTED, weight=600)
    s.text(x, 239, "U₁ = Z₁₁I₁ + Z₁₂I₂", size=18, mono=True)
    s.text(x, 272, "U₂ = Z₂₁I₁ + Z₂₂I₂", size=18, mono=True)
    s.text(x, 313, "互易网络：Z₁₂ = Z₂₁", size=15, fill=MUTED)
    s.rect(x, 338, 4, 90, fill=RED)
    s.text(x + 24, 361, "对照 KVL 系数", size=14, fill=RED, weight=650)
    s.text(x + 24, 396, "Z_A = Z₁₁ − Z₁₂", size=18, mono=True)
    s.text(x + 260, 396, "Z_C = Z₂₂ − Z₁₂", size=18, mono=True)
    s.text(x + 24, 429, "Z_B = Z₁₂", size=18, fill=TEAL, weight=650, mono=True)

    s.line(48, 423, 720, 423, stroke=RULE, width=1)
    s.text(48, 452, "纯串联器件：Z_B → ∞（对地支路开路）", size=15, weight=650)
    s.text(48, 482, "Zser(s) = 1/Y_B(s) = −1/Y₁₂(s)", size=19, fill=RED, mono=True)
    s.text(480, 480, "绕开常规 Z 矩阵奇异", size=13, fill=MUTED)
    return s.finish()


def svg_z_series() -> str:
    """Impedance-domain series synthesis, including negative-residue handling."""
    s = _SVG("阻抗域逐项串联综合与负留数处理")
    _eyebrow(s, "PATH B · SERIES SYNTHESIS / FOSTER-I")
    s.text(48, 85, "Z(s) = d + s·e + Σ cₖ/(s − aₖ)", size=23, weight=650, mono=True)
    s.text(1352, 83, "阻抗相加 = 支路串联", size=16, fill=RED, weight=650, anchor="end")
    for x in [344, 674, 1004]:
        s.line(x, 109, x, 359, stroke=RULE, width=1)

    s.text(48, 127, "01  常数项与一次项", size=17, weight=650)
    _resistor_h(s, 58, 174, 218, "Rser", INK)
    _inductor_h(s, 174, 310, 218, "Lser", INK)
    s.lines(60, 324, ["Lser = e", "Rser = d − ΣR_RL"],
            size=16, leading=31, mono=True)

    s.text(368, 127, "02  实极点 · cₖ > 0", size=17, weight=650)
    s.text(368, 153, "全正 R ∥ C", size=14, fill=COBALT, weight=650)
    _parallel_rc(s, 374, 644, 222, "RC", COBALT)
    s.lines(382, 324, ["C = 1/cₖ", "R = −cₖ/aₖ"],
            size=16, leading=31, mono=True)

    s.text(698, 127, "03  实极点 · cₖ < 0", size=17, fill=RED, weight=650)
    s.text(698, 153, "(R ∥ L) − R，−R 并入 d", size=14, fill=RED, weight=650)
    _parallel_rc(s, 704, 974, 222, "RL", RED)
    s.lines(712, 316, ["R = cₖ/aₖ > 0", "L = −cₖ/aₖ² > 0"],
            size=15, leading=29, mono=True)

    s.text(1028, 127, "04  共轭复极点对", size=17, weight=650)
    s.text(1028, 153, "满足 Foster 条件 → 全正 R ∥ L ∥ C", size=14, fill=TEAL, weight=650)
    left, right = 1050, 1320
    s.line(1018, 240, left, 240, stroke=TEAL, width=1.7)
    s.line(right, 240, 1340, 240, stroke=TEAL, width=1.7)
    s.line(left, 200, left, 280, stroke=TEAL, width=1.7)
    s.line(right, 200, right, 280, stroke=TEAL, width=1.7)
    _resistor_h(s, left, right, 200, "R", TEAL, -18, 13)
    _inductor_h(s, left, right, 240, "L", TEAL, -18, 13)
    _capacitor_h(s, left, right, 280, "C", TEAL, 31, 13)
    _junction(s, left, 240, TEAL)
    _junction(s, right, 240, TEAL)
    s.lines(1036, 329, ["并联局部支路", "再与其他支路首尾串联"],
            size=14, leading=28, fill=MUTED)

    s.line(48, 376, 1352, 376, stroke=INK, width=1.1)
    s.text(48, 405, "串联组装 · Foster-I 型局部等效电路", size=14, fill=MUTED, weight=600)
    _terminal(s, 62, 452)
    _box_h(s, 62, 350, 452, "Rser + sLser", INK, h=48, size=15)
    _box_h(s, 350, 670, 452, "多级 R ∥ C", COBALT, h=48, size=15)
    _box_h(s, 670, 990, 452, "多级 R ∥ L", RED, h=48, size=15)
    _box_h(s, 990, 1338, 452, "多级 R ∥ L ∥ C", TEAL, h=48, size=15)
    _terminal(s, 1338, 452)
    return s.finish()


def _series_block(
    s: _SVG, x1: float, x2: float, y: float, title: str,
    lines: list[str], color: str,
) -> None:
    s.rect(x1, y - 43, x2 - x1, 86, fill=PAPER, stroke=color, width=1.3, rx=3)
    s.text((x1 + x2) / 2, y - 13, title, size=14, fill=color,
           weight=650, anchor="middle")
    s.lines((x1 + x2) / 2, y + 12, lines, size=10.5, leading=20,
            fill=MUTED, anchor="middle", mono=True)


def _series_chain(
    s: _SVG, x: float, top: float, color: str,
    c1: str, r100: str, l2: str, r3: str,
    examples: tuple[list[str], list[str], list[str]],
) -> None:
    """Draw a two-row, single-series-path stage with a return routing channel."""
    bottom = top + 195
    left, right = x + 50, x + 205
    _terminal(s, x + 5, top, color)
    s.text(x + 5, top - 20, "P1", size=13, weight=650, anchor="middle", mono=True)
    s.line(x + 5, top, left, top, stroke=color, width=1.7)
    s.line(left, top - 27, left, top + 27, stroke=color, width=1.7)
    s.line(right, top - 27, right, top + 27, stroke=color, width=1.7)
    _capacitor_h(s, left, right, top - 27, c1, color, -20, 12.5)
    _resistor_h(s, left, right, top + 27, r100, color, 39, 12.5)
    _junction(s, left, top, color)
    _junction(s, right, top, color)
    _inductor_h(s, right, x + 350, top, l2, color, -23, 12.5)
    _resistor_h(s, x + 350, x + 500, top, r3, color, -23, 12.5)
    s.line(x + 500, top, x + 590, top, stroke=color, width=1.7)
    s.line(x + 590, top, x + 590, bottom, stroke=color, width=1.7)

    # The lower row is the same single series path, routed back toward P2.
    s.line(x + 590, bottom, x + 72, bottom, stroke=color, width=1.7)
    s.line(x + 72, bottom, x + 5, bottom, stroke=color, width=1.7)
    _series_block(s, x + 442, x + 582, bottom, "7 级 R∥C", examples[0], color)
    _series_block(s, x + 292, x + 432, bottom, "2 级 R∥L", examples[1], color)
    _series_block(s, x + 72, x + 282, bottom, "3 级 R∥L∥C", examples[2], color)
    _terminal(s, x + 5, bottom, color)
    s.text(x + 5, bottom - 20, "P2", size=13, weight=650, anchor="middle", mono=True)


def svg_cap_circuit_compare() -> str:
    """Compare the parallel VF network with the vendor series network."""
    s = _SVG("VF 导纳综合与 Murata 官方串联电路对照")
    _eyebrow(s, "CAPACITOR EXAMPLE · TOPOLOGY COMPARISON")
    s.line(700, 65, 700, 443, stroke=RULE, width=1)
    s.text(38, 83, "VF 导纳综合 · 并联型", size=22, fill=RED, weight=650)
    s.text(38, 111, "12 条支路 = 8×RL + 4×RLC · 32 个元件", size=14, fill=MUTED)
    s.text(730, 83, "Murata 官方 .mod · 串联型", size=22, fill=COBALT, weight=650)
    s.text(730, 111, "15 级串联支路 · 31 个元件 · 全正 R, L, C", size=14, fill=MUTED)

    xl, xr = 100, 630
    s.line(xl, 145, xl, 385, width=1.8)
    s.line(xr, 145, xr, 385, width=1.8)
    # Representative real-pole RL branch.
    _resistor_h(s, xl, 285, 160, "0.996 Ω", COBALT, -20, 13)
    _inductor_h(s, 285, xr, 160, "0.908 nH", COBALT, -20, 13)
    s.text(112, 201, "实极点 RL 支路之一", size=12.5, fill=MUTED)
    # Representative conjugate-pair branch: R1-L1-(R2||C1).
    _resistor_h(s, xl, 275, 292, "26.0 mΩ", RED, -20, 12.5)
    _inductor_h(s, 275, 445, 292, "0.399 nH", RED, -20, 12.5)
    left, right = 465, 610
    s.line(445, 292, left, 292, stroke=RED, width=1.7)
    s.line(right, 292, xr, 292, stroke=RED, width=1.7)
    s.line(left, 250, left, 334, stroke=RED, width=1.7)
    s.line(right, 250, right, 334, stroke=RED, width=1.7)
    _resistor_h(s, left, right, 250, "−0.984 Ω", RED, -18, 11.5)
    _capacitor_h(s, left, right, 334, "85.8 nF", RED, 29, 11.5)
    _junction(s, left, 292, RED)
    _junction(s, right, 292, RED)
    s.text(112, 367, "主谐振 RLC1 · 其余支路省略", size=12.5, fill=MUTED)
    # External terminals connect to the same two rails.
    s.line(55, 385, xl, 385, width=1.8)
    s.line(xr, 385, 675, 385, width=1.8)
    _terminal(s, 55, 385)
    _terminal(s, 675, 385)
    s.text(55, 367, "P1", size=13, weight=650, anchor="middle", mono=True)
    s.text(675, 367, "P2", size=13, weight=650, anchor="middle", mono=True)
    for x, y in [(xl, 160), (xr, 160), (xl, 292), (xr, 292), (xl, 385), (xr, 385)]:
        _junction(s, x, y)

    _series_chain(
        s, 730, 180, COBALT,
        "C1 = 97.3 nF", "R100 = 5.00 GΩ",
        "L2 = 190 pH", "R3 = 15.8 mΩ",
        (["介质损耗"], ["趋肤效应"], ["高频谐振"]),
    )
    s.line(38, 433, 662, 433, stroke=RULE, width=1)
    s.line(730, 433, 1362, 433, stroke=RULE, width=1)
    s.text(38, 459, "允许局部负 R / L；需核对总网络无源性", size=13, fill=MUTED)
    s.text(730, 459, "按经验拓扑组织全正物理元件", size=13, fill=MUTED)
    s.text(700, 489, "内部拓扑不同；外端口特性在测试频段与给定误差内近似一致。",
           size=14, fill=RED, weight=600, anchor="middle")
    return s.finish()


def svg_series_circuit_compare() -> str:
    """Compare the all-positive Zser synthesis with the vendor network."""
    s = _SVG("Zser 阻抗域反推与 Murata 官方串联电路对照")
    _eyebrow(s, "CAPACITOR EXAMPLE · ZSER / ALL-POSITIVE SYNTHESIS")
    s.line(700, 65, 700, 438, stroke=RULE, width=1)
    s.text(38, 80, "Zser · 阻抗域 VF 反推", size=22, fill=TEAL, weight=650)
    s.text(38, 107, "15 级串联支路 · 31 个元件 · 全正 R, L, C", size=14, fill=MUTED)
    s.text(730, 80, "Murata 官方 .mod", size=22, fill=COBALT, weight=650)
    s.text(730, 107, "15 级串联支路 · 31 个元件 · 全正 R, L, C", size=14, fill=MUTED)

    _series_chain(
        s, 38, 177, TEAL,
        "C1 = 97.26 nF", "R100 = 5.000 GΩ",
        "L2 = 190.0 pH", "R3 = 15.85 mΩ",
        (
            ["11.22 µF / 354.5 Ω", "… 10.83 mΩ"],
            ["20.35 pH / 0.2098 Ω", "91.49 pH / 73.27 mΩ"],
            ["410.5 nF / 20.38 pH", "… 8.842 pF / 35.37 pH"],
        ),
    )
    _series_chain(
        s, 730, 177, COBALT,
        "C1 = 97.3 nF", "R100 = 5.00 GΩ",
        "L2 = 190 pH", "R3 = 15.8 mΩ",
        (
            ["11.2 µF / 355 Ω", "… 10.8 mΩ"],
            ["20.3 pH / 0.210 Ω", "91.5 pH / 73.3 mΩ"],
            ["411 nF / 20.4 pH", "… 8.84 pF / 35.4 pH"],
        ),
    )
    s.text(38, 432, "仅由 .s2p 反推 · 负留数按 (R∥L)−R 处理", size=13, fill=MUTED)
    s.text(730, 432, "官方参数保留 3 位有效数字", size=13, fill=MUTED)
    s.line(38, 449, 1362, 449, stroke=RULE, width=1)
    s.text(38, 476, "频域误差 0.00005 dB rms · 相对偏差中位数 0.09%",
           size=14, fill=TEAL, weight=600)
    s.text(1362, 476, "外端口特性在测试频段与给定误差内近似一致",
           size=14, fill=RED, weight=600, anchor="end")
    return s.finish()


def svg_idem_pipeline() -> str:
    """Eight-stage IdEM workflow reconstructed by the local replica notes."""
    s = _SVG("IdEM 八步处理流水线")
    _eyebrow(s, "IDEM · IDENTIFICATION OF ELECTRICAL MACROMODELS")
    s.text(48, 84, "以 Vector Fitting 为核心，外围补充多端口与无源性处理", size=23, weight=650)
    xs = [48, 374, 700, 1026]
    top_items = [
        ("01", "预处理", ["频段裁剪 · 加权", "互易约束 S = Sᵀ"]),
        ("02", "SK 极点重定位", ["Sanathanan–Koerner", "线性化迭代"]),
        ("03", "共享极点", ["P×P 矩阵共用极点", "控制状态数规模"]),
        ("04", "稳定翻转", ["Pole Flipping", "强制 Re(p) < 0"]),
    ]
    bottom_items = [
        ("08", "精修与综合", ["Foster · 状态空间", "Laplace · HSPICE RFM"]),
        ("07", "无源性加强", ["Hamiltonian 判据", "对残差施加最小扰动"]),
        ("06", "DC / 频点约束", ["固定 s = 0 与关键频点", "关注 PDN 低频行为"]),
        ("05", "Adding & Skimming", ["自动增阶 · 剔除假极点", "停滞判据控制迭代"]),
    ]

    def draw_item(x: float, y: float, item: tuple[str, str, list[str]]) -> None:
        num, title, notes = item
        s.line(x, y, x + 270, y, stroke=RULE, width=1)
        s.text(x, y + 31, num, size=13, fill=RED, weight=700, mono=True)
        title_size = 16 if len(title) > 18 else 18
        s.text(x + 36, y + 31, title, size=title_size, weight=650)
        s.lines(x, y + 72, notes, size=14, leading=29, fill=MUTED)

    for x, item in zip(xs, top_items):
        draw_item(x, 119, item)
    for x, item in zip(xs, bottom_items):
        draw_item(x, 307, item)
    for i in range(3):
        _arrow(s, xs[i] + 275, 213, xs[i + 1] - 30, 213,
               color=RED if i == 2 else INK, width=1.2, head=7)
    s.path("M 1290 236 L 1290 275 L 1260 275 L 1260 298",
           stroke=INK, width=1.2)
    _arrow(s, 1260, 275, 1260, 299, color=RED, width=1.2, head=7)
    for i in range(3, 0, -1):
        _arrow(s, xs[i] - 28, 401, xs[i - 1] + 278, 401,
               color=RED if i == 1 else INK, width=1.2, head=7)
    s.line(48, 453, 1352, 453, stroke=INK, width=1.1)
    s.text(48, 482, "依据本地 idem_replica 对 idemmp_fitting.exe 的逆向整理",
           size=13, fill=MUTED, mono=True)
    s.text(1352, 482, "共享极点 · 自适应定阶 · DC 约束 · 无源性加强",
           size=13, fill=MUTED, anchor="end")
    return s.finish()


def svg_ecosystem() -> str:
    """Six SI/PI applications connected to one rational-function core."""
    s = _SVG("有理函数与 Vector Fitting 的 SI/PI 应用生态")
    _eyebrow(s, "SI / PI ECOSYSTEM · ONE SHARED MATHEMATICAL CORE")
    s.text(48, 79, "一类共同数学表达，连接频域、时域与集总电路", size=23, weight=650)

    left_x, right_x, w = 48, 992, 360
    left_tops = [104, 224, 344]
    right_tops = [104, 224, 344]
    centers = [153, 273, 393]
    # Connections are drawn first so labels remain crisp and unobstructed.
    for y in centers:
        _arrow(s, 520, 250, left_x + w, y, color=RULE, width=1.3, head=6)
        _arrow(s, 880, 250, right_x, y, color=RULE, width=1.3, head=6)
        s.circle(520, 250, 3, fill=RED, stroke=None)
        s.circle(880, 250, 3, fill=RED, stroke=None)

    s.rect(520, 184, 360, 136, fill=PAPER, stroke=INK, width=1.5, rx=2)
    s.rect(520, 184, 5, 136, fill=RED)
    s.text(700, 226, "有理函数逼近", size=26, weight=700, anchor="middle")
    s.text(700, 264, "Vector Fitting / 极点—留数", size=18, fill=RED,
           weight=600, anchor="middle", mono=True)
    s.text(700, 296, "共同数学内核", size=14, fill=MUTED, anchor="middle")

    left = [
        ("01", "宽带 EM 扫频加速",
         ["HFSS 插值扫频 · Sigrity PowerSI AFS", "稀疏频点 → 连续宽带模型"]),
        ("02", "SPICE 时域瞬态仿真",
         ["递归卷积 · O(1) 递推", "眼图 · SSN · .sNp / .rfm"]),
        ("03", "S 参数检查与有限外推",
         ["无源性 · 因果性 · 渐近行为", "DC / 带外小范围预测与验证"]),
    ]
    right = [
        ("04", "PDN 电源完整性联仿",
         ["宏模型 · 非线性 VRM", "联合芯片开关电流源"]),
        ("05", "器件与互连等效电路提取",
         ["MLCC · 磁珠 · 过孔 · 连接器", "分立 RLC · SPICE 子电路"]),
        ("06", "频变损耗与色散建模",
         ["趋肤效应 · 粗糙度 · 介质色散", "多级 RL/RC → 时域或 FDTD"]),
    ]

    def draw_node(x: float, top: float, item: tuple[str, str, list[str]]) -> None:
        num, title, notes = item
        s.line(x, top, x + w, top, stroke=RULE, width=1)
        s.text(x, top + 28, num, size=12.5, fill=RED, weight=700, mono=True)
        s.text(x + 34, top + 28, title, size=17, weight=650)
        s.lines(x, top + 63, notes, size=13.5, leading=26, fill=MUTED)

    for top, item in zip(left_tops, left):
        draw_node(left_x, top, item)
    for top, item in zip(right_tops, right):
        draw_node(right_x, top, item)

    s.line(48, 456, 1352, 456, stroke=INK, width=1.1)
    s.text(700, 484, "稀疏频点 → 连续宽带 · 频域表格 → 时域递推 · 有理模型 → 有限频域外推",
           size=14, fill=MUTED, anchor="middle")
    return s.finish()


def svg_pdn_cosim() -> str:
    """Chip-Package-Board PDN co-simulation with VRM, multiport macromodel, CPM, and three droops."""
    s = _SVG("多端口 PDN 宏模型与非线性 VRM、CPM 联合瞬态仿真架构")
    _eyebrow(s, "POWER INTEGRITY · CHIP–PACKAGE–BOARD CO-SIMULATION")
    s.text(48, 76, "三方时域联仿链路：非线性 VRM → 多端口 PDN 宏模型 → 芯片 CPM", size=22, weight=650)

    # Top row: 3 coupled blocks (y = 104 .. 284)
    # Block 1: Nonlinear VRM
    s.rect(48, 108, 336, 152, fill="#FFFFFF", stroke=INK, width=1.4, rx=2)
    s.rect(48, 108, 5, 152, fill=COBALT)
    s.text(70, 136, "01 · 非线性 VRM 模型", size=17, weight=700, fill=COBALT)
    s.lines(70, 166, [
        "多相 Buck / 大信号平均化模型",
        "PWM 环路 · 电感饱和 · AVP 负载线",
        "大电流突卸过冲与环路相位裕度",
    ], size=13.5, leading=26, fill=INK)

    # Block 2: Multiport PDN Macromodel (center highlight)
    s.rect(456, 108, 488, 152, fill="#FFFFFF", stroke=INK, width=1.6, rx=2)
    s.rect(456, 108, 488, 4, fill=RED)
    s.text(478, 138, "02 · 多端口 PDN 宏模型（Vector Fitting / IdEM）", size=17, weight=700, fill=RED)
    s.lines(478, 168, [
        "PCB + 封装 + 吸收后的去耦电容阵列（30~163 端口）",
        "共享极点状态空间 / .rfm · 强制 DC 电阻（enforceDC）",
        "全频段无源加强（σmax ≤ 1），防止与有源环路自激",
    ], size=13.5, leading=26, fill=INK)

    # Block 3: Chip CPM
    s.rect(1016, 108, 336, 152, fill="#FFFFFF", stroke=INK, width=1.4, rx=2)
    s.rect(1016, 108, 5, 152, fill=TEAL)
    s.text(1038, 136, "03 · 芯片电源模型 (CPM)", size=17, weight=700, fill=TEAL)
    s.lines(1038, 166, [
        "片上 R–C 电源网格 + 片上 MIM/MOS 电容",
        "各电源域 / Bump 分布式开关电流源 Iₖ(t)",
        "观测片上节点实时电压 V_die(t)",
    ], size=13.5, leading=26, fill=INK)

    # Power & Bump arrows
    _arrow(s, 384, 164, 456, 164, color=INK, width=2.0, head=8)
    s.text(420, 150, "V_out", size=12, fill=MUTED, anchor="middle", mono=True)
    for y_b, lbl in [(142, "Bump 1"), (184, "Bump 2"), (226, "Bump K")]:
        _arrow(s, 944, y_b, 1016, y_b, color=TEAL, width=1.6, head=7)
        s.text(980, y_b - 9, lbl, size=10.5, fill=MUTED, anchor="middle", mono=True)

    # Remote Sense feedback loop below blocks 1 & 2
    s.line(700, 260, 700, 294, stroke=COBALT, width=1.5, dash="5,4")
    s.line(700, 294, 216, 294, stroke=COBALT, width=1.5, dash="5,4")
    _arrow(s, 216, 294, 216, 260, color=COBALT, width=1.6, head=7)
    s.text(458, 286, "Remote Sense ± 远程反馈采样（封装下 / 近芯片端闭环稳压）",
           size=12.5, fill=COBALT, weight=600, anchor="middle")

    # Bottom section: 3-Droop Time-Scale & Dominant Physics Strip (y = 322 .. 462)
    s.line(48, 320, 1352, 320, stroke=INK, width=1.2)
    s.text(48, 348, "时域瞬态观测 V_die(t) — 三级电源跌落（Three Droops）对应关系", size=15.5, weight=700)

    droops = [
        ("1st Droop · 高频首跌", "几 ns ~ 数十 ns · 10 MHz–数百 MHz", "片上电容 C_die ↔ 封装电感 L_pkg 谐振", RED),
        ("2nd Droop · 中频次跌", "数百 ns ~ 几 µs · 100 kHz–10 MHz", "封装 + PCB 陶瓷 MLCC ↔ 平面电感", COBALT),
        ("3rd Droop · 低频慢跌", "数 µs ~ 数十 µs · DC–100 kHz", "Bulk 电容 + VRM 控制环路响应速度", TEAL),
    ]
    xs = [48, 496, 944]
    for x, (title, band, mech, col) in zip(xs, droops):
        s.rect(x, 366, 408, 92, fill="#FFFFFF", stroke=RULE, width=1.1, rx=2)
        s.rect(x, 366, 4, 92, fill=col)
        s.text(x + 18, 391, title, size=15, weight=700, fill=col)
        s.text(x + 18, 417, band, size=12.5, fill=MUTED, mono=True)
        s.text(x + 18, 444, mech, size=13.5, fill=INK)

    s.text(48, 486, "频域扫频务必覆盖 DC + 低频对数点（10 Hz 起）至 GHz，且端口参考地定义在 PCB/封装/CPM 之间保持一致。",
           size=13, fill=MUTED)
    return s.finish()


def svg_rfm_statespace() -> str:
    """HSPICE .rfm pole-residue file anatomy mapped to 3-tier state-space acceleration."""
    s = _SVG("HSPICE .rfm 文件结构与状态空间递归卷积三层加速原理")
    _eyebrow(s, "HSPICE .RFM · STATE-SPACE RECURSIVE CONVOLUTION")
    s.line(690, 62, 690, 448, stroke=RULE, width=1.1)

    # Left half: Real HSPICE VERSION 200600 .rfm anatomy
    s.text(48, 86, "左：HSPICE .rfm = 极点–留数解的直存文本", size=20, weight=700)
    s.text(48, 112, "不展开成 RLC / 受控源，由 S-element 原生读取（VERSION 200600）", size=13, fill=MUTED)

    s.rect(48, 130, 610, 232, fill="#0F172A", stroke=INK, width=1.2, rx=2)
    rfm_lines = [
        ("VERSION 200600  |  NPORT P  |  MATRIX_TYPE S  |  Z0 50", "#94A3B8"),
        ("BEGIN 1 1", "#F8FAFC"),
        ("  CONST   d_11                     # 高频常数项 D_11", "#F87171"),
        ("  DELAY   tau_11                   # 可选纯传输延迟 exp(-s·τ)", "#38BDF8"),
        ("  BEGIN_REAL M                     # 实极点 Re(a_k) < 0", "#F8FAFC"),
        ("    (-Re a_k)   (Re c_k)           # c_k / (s + damping)", "#FCD34D"),
        ("  BEGIN_COMPLEX K                  # 共轭对（只存 1 代表项）", "#F8FAFC"),
        ("    (-Re a_p)  (-Im a_p)  Re(c_p)  Im(c_p)", "#34D399"),
        ("END", "#F8FAFC"),
    ]
    for idx_l, (txt, col) in enumerate(rfm_lines):
        s.text(66, 158 + idx_l * 23, txt, size=12.5, fill=col, mono=True)

    # 3-line wrapper note
    s.rect(48, 378, 610, 68, fill="#FFFFFF", stroke=RULE, width=1.1, rx=2)
    s.rect(48, 378, 4, 68, fill=COBALT)
    s.text(66, 402, "SPICE 调用只需 3 行 S-element 包装：", size=13, weight=700, fill=COBALT)
    s.text(66, 428, "S1 p1 ref1 ... mname=m_s   |   .model m_s S n=P rfmfile='model.rfm'", size=12.2, fill=INK, mono=True)

    # Right half: 3-tier speed-up architecture
    rx = 724
    s.text(rx, 86, "右：状态空间法与 .rfm 的三层加速机制", size=20, weight=700)
    s.text(rx, 112, "为什么大端口 S 参数瞬态仿真能从不可算变成秒级完成", size=13, fill=MUTED)

    tiers = [
        ("01", "指数核无记忆性：O(Nₜ²) → O(1) 递推",
         ["极点项 cₖ/(s−aₖ) 时域为纯指数 cₖe^(aₖt)，满足状态递推：",
          "xₖ[n] = αₖ·xₖ[n−1] + β₀·u[n] + β₁·u[n−1]（与总步数无关）"], RED),
        ("02", "共享极点 + 块对角解耦：P²N → P·N",
         ["多端口共用一组极点，状态维数缩小 P 倍（100 端口省 100×）",
          "状态矩阵 A 呈 1×1 / 2×2 块对角，各模态独立更新无需稠密求逆"], COBALT),
        ("03", ".rfm 内部闭环更新，不膨胀全局 MNA 矩阵",
         ["实测 30 端口 PDN 展开成状态空间 .sp 含 74,400 个 G 源（>8 万器件）",
          ".rfm 仅向主矩阵暴露 P 端口诺顿等效，省去海量内部节点 LU 分解"], TEAL),
    ]
    for idx_t, (num, head, lines_t, col) in enumerate(tiers):
        ty = 132 + idx_t * 108
        s.rect(rx, ty, 628, 96, fill="#FFFFFF", stroke=RULE, width=1.1, rx=2)
        s.rect(rx, ty, 4, 96, fill=col)
        s.text(rx + 18, ty + 27, num, size=14, weight=700, fill=col, mono=True)
        s.text(rx + 50, ty + 27, head, size=15.5, weight=700, fill=INK)
        s.lines(rx + 50, ty + 56, lines_t, size=13, leading=24, fill=MUTED)

    s.line(48, 464, 1352, 464, stroke=INK, width=1.1)
    s.text(700, 488, "状态空间方程：ẋ(t) = A·x(t) + B·u(t),  y(t) = C·x(t) + D·u(t)  ——  兼顾数值稳定性与百端口仿真效率",
           size=13.5, fill=MUTED, anchor="middle")
    return s.finish()
