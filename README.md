# 从 LTI 系统到等效电路：Vector Fitting、电路综合与 SI/PI 工程实践

一组面向组内技术交流的 **SI / PI 工程笔记与交互式演示课件**，主线从 LTI 系统的常系数微分方程与有理函数表示出发，梳理 **Vector Fitting** 的核心算法、导纳/阻抗两套等效电路综合推导、**Murata `0.1 µF` 电容 `.s2p`** 实测对比（导纳并联与全正串联对偶网表 + `ngspice` 频域/时域验证），再延伸到大规模多端口宏建模引擎 **IdEM**、**PDN × VRM × CPM 联仿**、**HSPICE `.rfm` 与状态空间加速**，以及**等效电路扫参反向构造可控串扰 `.s4p`**。

---

## 主要交付物

| 文件 | 说明 |
|---|---|
| `slides/s2p-vector-fitting-pro.html` | **Pro 交互式单文件网页版（42 页，推荐）**：Swiss Editorial 排版，所有图像/内联矢量图/网表自包含，离线双击即开；内置 3 个互动演示（$s$ 平面极点拖拽、VF 迭代演示、电路逐项并联拼装）与网表查看抽屉 |
| `slides/s2p-vector-fitting.html` | 标准网页版（39 页，交互演示 + 内嵌图） |
| `slides/s2p-vector-fitting.pptx` | 可编辑 PPTX 版（39 页，16:9，内嵌高清图表与 GIF 动画） |
| `netlists/cap_vf884.sp` | 按导纳 Π 型并联综合生成的 Murata 电容 SPICE 等效电路（12 条并联支路 / 32 元件） |
| `netlists/cap_vf_series_pos.sp` | 按阻抗串联对偶 + 负留数 `R∥L` 吸收生成的全正元件 SPICE 等效电路（31 元件全部为正） |
| `out/xtalk_sweep/channel_kc_*.s4p` | 等效电路扫参生成的 4 份严格无源四端口串扰示例（`k_C = 0.005 ~ 0.080`，`σ_max ≤ 0.99991`） |

课件文案同源于 `code/slides_content_v2.py`。

---

## 内容结构（Pro 版 42 页）

1. **Part 1 · 从 LTI 系统到 Vector Fitting（页 3–11）**
   - LTI 电路 → 常系数微分方程 → 拉普拉斯变换 → 有理函数 $H(s)=B(s)/A(s)$ → 极点–留数展开
   - 互动演示 1：$s$ 平面极点位置与时域冲激响应实时联动（支持鼠标拖动极点）
   - 乘 $\sigma(s)$ 线性化求解极点、约去猜想极点、$\text{eig}(A - b\tilde{c}^T)$ 与 Pole Flipping
   - 互动演示 2：真实 6 极点算例 VF 迭代收敛（Iter 0 误差 96.4% → Iter 2 收敛至 1.2%）
2. **Part 2 · Vector Fitting 之后的电路综合（页 12–21）**
   - $S \to Y$ 导纳 Π 型映射（2 端口 / 4 端口差分结构）与 $S \to Z$ 阻抗串联对偶路径
   - 极点归类映射：常数项、一次项、实极点（串联 RL / 并联 RC）、共轭复极点对（四元件 RLC 支路）
   - 文献中 3 处印刷符号差异核对与数值验算（残差 $3\times 10^{-16}$）
   - 互动演示 3：局部等效电路逐项并联拼装
3. **Part 3 · Murata 电容 `.s2p` 实测算例与官方 SPICE 对比（页 22–32）**
   - `GRM155R71C104KA88`（`0.1 µF`, 0402, 100 Hz – 6 GHz）拟合（`skrf.VectorFitting` 与等价 MATLAB `rational()`）
   - 导纳并联法（32 元件）vs 官方 `.mod`（33 元件）的频域 / 时域 `ngspice` 核对：频域 $|\Delta S_{21}|$ 0.0002 dB rms，SRF 对齐 26.623 MHz，瞬态最大偏差 1.95 µV
   - 阻抗串联对偶 + 负留数转 `R∥L`：得到 **31 / 31 全正元件**，与官方 `.mod` 各级参数相对偏差中位数 0.09%
4. **Part 4 · 多端口扩展、IdEM 调研与 SI/PI 工程延伸（页 33–42）**
   - 30 / 163 端口三大瓶颈（共享极点、自动定阶与假极点、无源性）及 IdEM 八步流程、Adding & Skimming 与 Hamiltonian 无源性加强
   - SI/PI 工具链共同数学表达（宽带 EM 自适应扫频 / 递归卷积瞬态 / 有限频域外推边界）
   - **延伸 01**：多端口 PDN 宏模型 × 非线性 VRM × 芯片 CPM 三方闭环时域联仿与三级电源跌落
   - **延伸 02**：HSPICE `.rfm`（`VERSION 200600`）与极点–留数对应关系，以及状态空间 $O(1)$ 递推与块对角解耦加速
   - **延伸 03**：等效电路扫参反向构造可控串扰 `.s4p`（保持 10 GHz RL 在 `−17.80 ~ −17.82 dB` 基本不变，NEXT/FEXT 抬升 `+23.4 / +23.9 dB`，全部严格无源）

---

## 重建与校验

```bash
python code/build_capacitor_884.py         # Murata s2p -> VF -> 导纳并联综合 + ngspice 核对
python code/build_capacitor_series_pos.py  # 阻抗串联对偶 -> 全正元件网表 + 官方 .mod 参数对照
python code/demo_xtalk_sweep.py            # 等效电路扫参生成 4 份无源 .s4p 及三联图
python code/render_html_pro.py             # 生成 42 页 slides/s2p-vector-fitting-pro.html
python code/audit_content_pro.py           # 数值一致性与离线完整性审计
python code/qa_html_pro.py                 # Playwright 全页布局/交互/打印回归测试
```
