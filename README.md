# s2p → 等效电路 · 教学 slides

一套 35 页的中文技术分享材料，主题是**用 Vector Fitting 把 S 参数拟合成有理函数、再综合成 RLC 电路**，后半部分讲清商用工具 **IdEM** 的算法原理。

所有图和第数字都由本目录的脚本真实跑出来，没有一个数字是手写的。

---

## 交付物

| 文件 | 用途 |
|---|---|
| `slides/s2p-vector-fitting.pptx` | 可编辑 PPT 版（35 页，16:9，图内嵌） |
| `slides/s2p-vector-fitting.html` | 单文件网页放映版（图 base64 内嵌，离线可开，← → 翻页，可直接打印成 PDF） |

两份内容来自同一份 `code/slides_content.py`，不会漂移。

---

## 课程主线

1. **Part 1–3（页 4–23）**：一颗 Murata 0.1 µF MLCC 的 s2p
   → 判定它是串联二端元件 → 梯度出 Zs → 矢量拟合 → 受约束 RLC 综合 → ngspice 回代 → **三方对比**
2. **Part 4（页 24–26）**：扩到 4 端口 / 上千频点，延迟带来的"阶数墙"
3. **Part 5（页 27–34）**：IdEM 的八步流水线、无源性、参数面板、导出形态

---

## 关键结论（都能在 slides 里找到对应图）

| 项目 | 数值 | 来源 |
|---|---|---|
| 数据 | Murata GRM155R71C104KA88，401 点，100 Hz–6 GHz | 官网 SimSurfing 接口 |
| 串联性判据 | `S11+S21 = 1`，`Z11=Z12=Z22`（相对差 7×10⁻¹⁶） | `out/part1_results.json` |
| 自由 VF（24 阶） | 全局 RMS 7.4×10⁻⁸，**逐点中位 1.1×10⁻⁶** | 同上 |
| RLC 综合 | 14 支路 / 29 元件，中位误差 5.2×10⁻³ | `netlists/fit_model.sp` |
| **我们的电路 vs s2p** | `|ΔS21|` **0.0013 dB rms / 0.0034 dB max**，`|ΔS11|` 9.5×10⁻⁴ | ngspice 回代 |
| **官方网表 vs s2p** | `|ΔS21|` 0.0018 dB rms / 0.0037 dB max，`|ΔS11|` 2.0×10⁻⁴ | 同上 |
| ngspice 链路自检 | 对解析解误差 2.2×10⁻⁹ | `test_ngspice.py` |
| 深谐振对照 | `|Z|min`：数据 0.0207 Ω@26.6 MHz，我们 0.0373 Ω@31.8 MHz，官方 0.0207 Ω | 教学用"第三个陷阱" |
| 4 端口 | 2002 点 / 16 个响应 / 0–40 GHz，数据自身 σ_max = 1.031 | `out/part2_results.json` |
| 无源性加强 | 违规 0.296 → 0，响应移动 0.319（1.08× 违规深度） | 同上 |
| 延迟墙 | 合成 3.34 ns 通道，160 阶仍只有 0.20 | 同上 |

---

## 目录结构

```
code/
  vfit.py             教学版矢量拟合（可读、带注释；已验证极点精确找回）
  sparam_lib.py       S/Z 互转、RLC 约束综合、SPICE 网表生成、ngspice 回代
  build_part1.py      电容案例全流程 → out/part1_results.json
  build_part2.py      4 端口 / 无源性 / 延迟案例 → out/part2_results.json
  figures.py          全部 12 张插图
  slides_content.py   ★ deck 的唯一内容源（35 页文案 + 数字）
  render_pptx.py      → slides/s2p-vector-fitting.pptx
  render_html.py      → slides/s2p-vector-fitting.html
  test_vfit.py        VF 正确性门禁（已知极点系统）
  test_ngspice.py     ngspice 链路正确性门禁
  shot_html.py        HTML 截图（排版自查）
data/                 Murata s2p + 官方 .mod（3 个容值）
netlists/             我们合成的网表 + 官方网表
figs/                 12 张插图
out/                  结果 JSON / npz / ngspice 中间文件 / 预览图
notes/idem_principles.md   IdEM 逆向资料整理（带出处标注）
```

## 数据来源（Murata SimSurfing）

s2p 和官方 `.mod` 网表都是直接从 SimSurfing 的接口取的（不需要登录）：

```
https://ds.murata.co.jp/simserve/characteristics?ReqType=GetSparameter&partnumbers=<P/N>
https://ds.murata.co.jp/simserve/characteristics?ReqType=GetNetList&partnumbers=<P/N>
```

本篇用的三个型号（都带官方网表，可做"标准答案"对比）：

| P/N | 规格 | 低频容值 | 自谐振 |
|---|---|---|---|
| `GRM155R71C104KA88` | 0402 / X7R / 0.1 µF / 16 V | 0.1 µF | ~26.6 MHz |
| `GRM155R61A105KE15` | 0402 / X5R / 1 µF / 10 V | 1 µF | — |
| `GRM21BR61A226ME51` | 0805 / X5R / 22 µF / 10 V | 22 µF | — |

官方网表是 **15 段的串联链**（并联 RC + 并联 RLC + 串联合并项），和我们综合出来的
14 段 29 元件拓扑是同一种语言 —— 这是整套材料能"三方对比"的前提。

---

## 重建

```bash
cd code
python build_part1.py      # ~20 s
python build_part2.py      # ~2 min
python figures.py          # ~30 s
python render_pptx.py
python render_html.py
```

依赖：numpy / scipy / matplotlib / python-pptx / scikit-rf / Pillow，ngspice，以及本机的
`C:\Users\z3312\code\idem_research`（IdEM 复刻实现，用于拟合核心与无源性加强）。

---

## 需要留意的地方

- **IdEM 的机构归属**：公开资料普遍记载它源自 Politecnico di Torino 的 Grivet-Talocia 组，
  但本机二进制里只有 `Copyright 2007–2025, Dassault Systemes Deutschland GmbH`。
  slides 里这条是**带保留说法**的，讲的时候别当已核实事实。
- **IdEM 参数默认值**有三处文档互相矛盾（`RejectPolesFactor`、`relocatePoles`、`threads`），
  集中在 `notes/idem_principles.md` §4，slides 只写了确定的那些。
- **第 16 页的"深谐振偏移 20%"是真的**，不是笔误：它和 `|ΔS21| = 0.003 dB` 同时成立，
  因为谐振谷里 |Z| 只有 0.02 Ω，对全局最小二乘几乎没有权重。这一页就是讲这件事。
- 4 端口案例用的是 `idem_refs/idem_4port_adaptive_model.s4p`（IdEM 自己导出的模型），
  所以 120 阶能拟合到 10⁻¹⁴ —— 这不代表真实测量数据也能这样。
- 延迟案例是**合成的**，只为演示机制，页面上有标注。
