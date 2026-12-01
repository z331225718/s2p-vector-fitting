# IdEM 拟合原理 · 讲义素材

> 用途：技术分享「如何把 S 参数拟合成等效电路」的后半部分（讲清商用工具 IdEM 在做什么）。
> 取材：本机逆向工程仓库 `C:\Users\z3312\code\idem_research`。括号内为溯源，**没有来源的数字不要上 slide**。
> 函数/参数名保留英文原词；「文档未覆盖」= 仓库里没有依据，需另找资料。

---

## 1. 一句话定位

**IdEM（Identification of Electrical Macromodels）是 CST Studio Suite 2026 自带的有理宏模型（rational macromodel）拟合工具：把采样的 S 参数拟合成稳定的 pole-residue 有理函数，再综合成 SPICE 网表，交给电路仿真器跑时域/频域。**（`IdEM-help-doc/idem/idem_overview.htm`；`README.md` "What it does"）

- **在流程里的位置**：S 参数（`.sNp` 或 `dum.h5`，测量或全波仿真）→ **拟合**（`idemmp_fitting.exe` → `mod.h5`）→ **无源性检查/加强**（`idemmp_passivity.exe`）→ **网表综合**（`idemmp_export.exe`）。（`REA_FINDINGS.md` §1、§7；`IdEM-help-doc/idem/idemmp_fitting.htm`）
- **谁做的**：二进制版权行 `IdEM Nov 28 2025. Copyright 2007-2025, Dassault Systemes Deutschland GmbH`，即 CST / Dassault Systèmes 商业发行。（`REA_FINDINGS.md` §1.2）算法血统是 Gustavsen & Semlyen 的 Vector Fitting + Sanathanan-Koerner 迭代。（`README.md` "Licence note"；`REA_FINDINGS.md` §4.1）
  - ⚠️ **归属机构（Politecnico di Torino / Grivet-Talocia 组）文档未覆盖**，唯一一手证据是上面那行版权。要讲这段历史得另找公开资料，别当已核实事实。
- **本机实证**：`C:\Program Files\CST Studio Suite 2026\AMD64\` 下同时有 `idem.exe`（1 967 616 B，Qt 程序，字符串只含 `IdEM`/`QApplication`，**不含** `idemmp`/`OptionsFittingSchema`）和 `idemmp_fitting.exe`（6 507 008 B，与 `REA_FINDINGS.md` §1 记录的字节数一致）—— 拟合核心在后者。同目录还有 `idemmp_passivity/causality/dc/checkaccuracy/export.exe`、`IdEMUI_AMD64.exe`、`IdEMBuilder_AMD64.exe`。
- **批处理**：5 个 `idemmp_*` 命令可单跑也可串成批处理文件，等效于 GUI 全部主操作。（`IdEM-help-doc/idem/idem_mpbatch.htm`）

---

## 2. 算法流水线（真实执行顺序，8 步）

阶段横幅来自二进制字符串表，且被商业工具自己的日志逐行验证：`initialization → first adding pass → adding-skimming pass → finalization`（`REA_FINDINGS.md` §1.2；`TARGET_COMPARISON.md` §3.2 引 IdEM 实跑输出 `Iteration n. 1 (initialization), Order = 4` … `Iteration n. 14 (finalization), Order = 82`）。

**① 预处理：带宽裁剪 / 权重 / 互易**
解决：只拟关心频段；让弱耦合条目也被照顾；用互易性加速全部提取步骤并降低内存（`idem_overview.htm` 原文：speed up in all steps of model extraction and reducing memory requirements）。跳过：带外噪声吃掉阶数；强端口把弱端口淹没在最小二乘里。参数：`-bandwidth`、`-sym`、`weights/frequency/relative/alpha`（1.0）、`weights/responses`。（`idemmp_fitting.htm`；`REA_FINDINGS.md` §4.6）

**② 频域 VF：Sanathanan-Koerner 极点重定位（FDVF）**
解决：`H(s) ≈ Σ R_n/(s−p_n) + D` 对 residues 线性、对 poles 非线性。引入同极点集的辅助函数 `σ(s)`，令 `σ(s)·H(s) ≈ N(s)`，把问题变成线性最小二乘；`σ(s)` 的零点即下一轮极点。跳过：极点位置完全不看数据，误差压不下去。参数：`iterations/initial`（默认 **3**，固定阶时也只跑这 3 轮）。（`REA_FINDINGS.md` §4.1/§4.3；`_readme_FittingOptions.htm` 的 `InitialIter`）

**③ 共享极点结构（`splits/none`，默认）**
解决：整个 P×P 矩阵共用**一组**极点，每个矩阵元素只解自己的 residues + D——「同一块结构只有一套谐振模式」的直接编码。跳过：每元素一套极点 → 状态数 ×P，网表爆炸，各元素极点互相矛盾。参数：`splitting/splits/type`（`none|column|row|all`），`p4poles`/`p4res` 选哪些响应参与极点/残差估计。（`REA_FINDINGS.md` §4.5；`_readme_FittingOptions.htm`）

**④ pole flipping（稳定性投影）**
解决：新极点里会混进 `Re(p) > 0` 的数值项，把 `Re(p)` 反射为 `−Re(p)`，模型立刻稳定、因果。跳过：出现随时间发散的模式，时域仿真直接炸。参数：`outOfBand/allowUnstablePoles`（默认 **false** —— 这个开关就是 pole flipping 本身）。IdEM 实跑日志：`Warning: Flipped 1 real pole(s).`（`REA_FINDINGS.md` §4.3；`TARGET_COMPARISON.md` §3.2）

**⑤ Adding & Skimming 自适应阶数 + 停滞判据**
解决：不用猜阶数。**Adding** 在 `||S_fit−S_data||_F` 最大的频点插 `order/increment` 个阻尼共轭极点（hard relocation），跑到 `accuracy/guaranteed`（**0.1**）；之后 **Adding-Skimming** 联合跑到 `accuracy/target`（**1e-3**）。**Skimming** 按能量 `E_n = ||R_n||_F / |Re(p_n)|` 打分，`E_n < relativeTolerance × mean(E)` 判 spurious，拔掉再插到高残差处。跳过：阶数靠猜；且会把测量噪声拟合成假谐振。参数：`order/min` 4、`order/increment` 2、`order/max`（GUI 40 / 帮助文档 `Nmax` **30**）、`skimming/relativeTolerance` 1e-3、`finalRelativeTolerance` 1e-3、`stagnation/alpha` **0.05** + `nBackSteps` **3**（连续 3 轮相对误差改善 <5% 就停止长阶 = 噪声地板探测器）。（`REA_FINDINGS.md` §5.1–5.4；`_readme_FittingOptions.htm`）

**⑥ DC / 频点约束 + 带外极拒收**
解决：把 s=0 的值钉死在实测 DC（PDN 低频全靠它）；指定频点精确复现；扔掉「跑到带外才谐振」的极点。跳过：DC 偏一点，下游去耦分析整条链偏移；带外极点白占阶数还破坏高频衰减。参数：`outOfBand/enforceDC`（默认 false）、`enforcePoints`、`rejectPoles/maxRelativeFrequency`（XSD **1.0**；帮助文档 `RejectPolesFactor` 默认 **Inf**，两边不一致）。（`REA_FINDINGS.md` §4.4/§5.5；`idemmp_fitting_xml.htm`）

**⑦ 无源性检查 + 加强**（见第 3 节）
解决：拟合准 ≠ 物理可实现。跳过：导出网表后仿真发散或出现虚假增益——这是「RMS 很好但 SI 结果不对」最常见的原因。参数：`enforceAsymptoticPassivity/@enabled`（true）、`passivityMargin`（0.001）、`relocatePoles`；独立工具侧 `PassivityMethod`（1=model-based）、`MaxHAMIterations`/`MaxSOCIterations`（各 50）。（`REA_FINDINGS.md` §6；`_readme_PassivityOptions.htm`）

**⑧ Finalization + 综合导出**
解决：`iterations/final`（**1**）轮 SK 稳定化 + 一轮 *final skimming*（逐个试删最低能量极点，误差涨幅 < `finalRelativeTolerance` 才真删），然后综合网表。跳过：留一堆零贡献极点，网表大一截、仿真变慢。实测 IdEM order 92 → finalization 后剩 82，砍掉 10 根。（`TARGET_COMPARISON.md` §3.1）

---

## 3. 无源性：判据、加强、为什么不能只拟合准

**3.1 两个判据**
- **扫频（必要不充分）**：全频段 `σ_max(S(jω)) ≤ 1`——无源网络任何频率都不放大能量。IdEM 明说这检查「必要但不充分」：扫过也不保证无源。（`idem_overview.htm`）
- **Hamiltonian（充要）**：写成状态空间 `(A,B,C,D)`，构造
  `H = [[A + B R⁻¹ Dᵀ C, B R⁻¹ Bᵀ], [−Cᵀ S⁻¹ C, −Aᵀ − Cᵀ D R⁻¹ Bᵀ]]`，`R = I − DᵀD`、`S = I − DDᵀ`。
  **`H` 无纯虚特征值 ⟺ 模型无源；其纯虚特征值恰好是 `σ_max = 1` 的穿越频率。**（`REA_FINDINGS.md` §6.2；`INTERFACES.md` §4.2 还记了早期把四块符号写反的教训：`D=0` 时两式相似，所以错式在常见 Y/Z 例子上「能过」，实测穿越频率 1.441153 vs 正确 2.171241）
- **通俗版**：Hamiltonian 特征值是一把标尺，量出「曲线正好贴着 1 这条红线」的频率；有一根纯虚的，就说明某频段越线。

**3.2 加强算法在做什么**
1. **渐近 SVD 截断**（`idemmp_fitting` 内）：`s→∞` 时 `H(s)→D`，要求 `σ_max(D) ≤ 1`。把 `D` 做 SVD、奇异值截到 `1 − margin`（`passivityMargin` 默认 **0.001**），再重解 residues 让响应尽量不动。IdEM 日志实证：`Model is not asymptotically passive (max sval = 1.18825)` → `Asymptotic passivity has been enforced successfully.`（19 端口；Test13 上是 `max sval = 16.2801`）（`REA_FINDINGS.md` §6.1；`idem_refs/REPORT.md` §4c）
2. **全带约束残差扰动**（`idemmp_passivity` 内）：在违反频点取奇异向量，要求 `Re(uᴴ ΔS(jω) v) ≤ (1 − margin) − σ_max`。因 `ΔS(jω) = Σ ΔR_n/(jω − p_n)` 对 residue 扰动**线性**，最小修正量就是一个小凸问题。三档实现：HAM（Hamiltonian 谱扰动）、SOC（二阶锥局部约束）、SOC+HAM（自动，默认）。（`REA_FINDINGS.md` §6.3；`idem_overview.htm`）

**3.3 仓库实测数字**（上 slide 请连网格一起写）
`passivity.py` 模块头（fitted 2-port S-model，dense grids）：违反 1.0e-3 → 响应改变 4.0e-3（rms ×1.00）；5.0e-3 → 1.2e-2（×1.01）；7.3e-3 → 1.6e-2（×1.02）；2.0e-2 → 4.0e-2（×1.08）。规律：**响应偏移 ≈ 1.2 × 违反深度**，rms 上升 ≈ 0.25 × violation；理论一阶下界是 `1.0×`（`|uᴴΔS v| ≤ ||ΔS||_F`），实际做到 1.16–1.2 倍已接近最优。

本机语料：`channel_16ghz_3db.s2p`（2 口，order 38）违反 5.39e-02 → 清零，相对 rms 代价 **×14.7**，`dS/violation = 1.16`；`channel_gen5_highloss.s4p`（4 口，order 18）2.10e-01 → 0，×1.00，0.45；`line_short`/`line_long`/`test_filter` 本来为 0 → **精确 no-op**（`max|dS| = 0`）。（`idem_replica/core/passivity.py` 模块头；`README.md` "Validated results"）

⚠️ **同一物理量在不同文档里数值不同**：`channel_16ghz_3db` 的违反，`README.md` 记 7.2e-03（2000 点网格）、`benchmark_results.csv` 记 0.0、`passivity.py` 表记 5.39e-02（dense grids）。原因见 `REA_FINDINGS.md` §11.3：**扫出的违反是「采样最大值」而非上界**，窄带违反随网格点数变。

商业工具自身证据：19 端口模型 `Passive: NO — 28 imaginary Hamiltonian eigenvalues in (0, 6.55898e+10)`；4 端口 `NO — 2 eigenvalues in (0, 3.40407e+13)`；而**19 端口输入数据本身是 `Passive: YES`** —— 带内违反是**拟合 artefact**；同时 `MOD/isPassive = -1`（拟合阶段从不给自己下无源结论）。（`idem_refs/REPORT.md` §4c）

**3.4 为什么不能只拟合准**
非无源模型接任意无源端接都可能不稳定（`idem_overview.htm` 原文：a non-passive model might become unstable depending on the termination networks）；非无源 ⇒ 时域可能发散，而 RMS 这个指标**完全看不见**——可以是 rms 9e-4 的「高精度」模型带着 5e-2 的 σ_max 违反（`passivity.py` 模块头明确点了这个组合）。反过来，**数据本身也可能非无源**（测量/仿真误差），所以正确顺序是先查数据、再查模型。

---

## 4. 选项面板对照表（`OptionsFittingSchema` v1.0：7 组 / 45 字段）

Schema 来源：可执行文件内嵌 XSD（`REA_FINDINGS.md` §2）；机器可读版本在 `webgui/options.py`（`schema()` 统计：order 6 + iterations 3 + errorControl 7 + weights 7 + splitting 6 + outOfBand 9 + misc 7 = **45**）。下表只列**真正要动的**，其余保持默认。

| 分组 / 字段（XSD 路径） | 默认 | 动不动 | 调错的典型现象 | 来源 |
|---|---|---|---|---|
| `order/type` | `auto` | **必看** | 改 `fixed` 就关掉自适应搜索：19 端口 fixed order 80 得 1.5697e-02，adaptive order 74 得 8.1090e-04 —— **差 19 倍** | `webgui/options.py`；`idem_refs/REPORT.md` §1 |
| `order/min` / `increment` / `max` | 4 / 2 / 40 | 是 | min 太高白算；increment 太大一次跳过最优阶；max 太低目标达不到就停 | `webgui/README.md` |
| `iterations/initial` | 3 | 少动 | 调小 → 极点未收敛就长阶，后面全歪；固定阶模式下**只有这 3 轮** | `_readme_FittingOptions.htm` |
| `iterations/postadding` | 1 | 少动 | 调大 = 每次加点都多跑 SK，时间涨 1.5 倍却**反而差 0.9%** | `TARGET_COMPARISON.md` §3.8 |
| `iterations/final` | 1 | 别动 | — | 同上 |
| `errorControl/accuracy/target` | **1e-3（绝对 RMS）** | **最重要** | 误当相对误差用 → 目标松/紧 5–6 倍（30 端口文件 `rms(\|S\|)=0.1743`，1e-3 绝对 ≈ 5.738e-03 相对） | `TARGET_COMPARISON.md` §1、§3.1、§5 |
| `accuracy/guaranteed` | 0.1 | 少动 | 它是「纯 Adding → Adding+Skimming」的切换门槛，不是终目标；太小会迟迟不 skimming | `_readme_FittingOptions.htm` |
| `stagnation/alpha` + `nBackSteps` | 0.05 / 3 | 是（看噪声） | alpha 小 → 过早判停滞、阶数不足；大 → 一路涨到 max，过拟合噪声 | `REA_FINDINGS.md` §5.3 |
| `skimming/relativeTolerance` | 1e-3 | 是 | 调大 → 真实极点被当 spurious 拔掉，响应系统性偏差（IdEM 有保护串 `All poles seem to be spurious. Check skimming threshold!`） | `REA_FINDINGS.md` §5.2 |
| `skimming/finalRelativeTolerance` | 1e-3 | 少动 | 调大 → 砍掉有用极点；调小 → 一根砍不掉，网表不精简 | `_readme_FittingOptions.htm` |
| `weights/frequency/relative/alpha` + `relativeThreshold` | 1.0 / 1e-6 | 是 | alpha=1 相对误差（照顾弱条目），alpha=0 退化成绝对误差（弱耦合被无视）；阈值太小 → 权重爆、数值病态 | `REA_FINDINGS.md` §4.6 |
| `splitting/splits/type` | `none` | 仅超大端口数时动 | 改 `column`/`all` → 极点不再共享，状态数 ×P，内存时间爆炸，也丢了「一套模式」的物理一致性 | `REA_FINDINGS.md` §4.5 |
| `outOfBand/enforceDC` | false | **PDN 低频必开** | 不开 → DC 不是实测值，去耦分析整体偏 | `idemmp_fitting_xml.htm` |
| `enforceAsymptoticPassivity/@enabled` + `passivityMargin` | true / 0.001 | 只留意 | 关掉 → 高频可能 `σ_max(D) > 1`；margin 调大 → 高频被压成人为有耗 | `REA_FINDINGS.md` §6.1 |
| `outOfBand/allowUnstablePoles` | **false** | 绝对别开 | 设 true 就是关掉 pole flipping，不稳定极点直接进模型 | `REA_FINDINGS.md` §4.3 |
| `outOfBand/rejectPoles/maxRelativeFrequency` | 1.0（XSD）/ `Inf`（帮助文档） | 少动 | 设小 → 带内边缘的合法极点被扔 | `REA_FINDINGS.md` §5.5 |
| `options/threads` | 2（XSD）/ `-nThreads` 8（命令行） | 是 | 只影响速度，不影响结果 | `REA_FINDINGS.md` §2；`idemmp_fitting.htm` |

**必须提前交代的三处文档互相矛盾**（讲时说「以实测/日志为准」）：① `RejectPolesFactor` 默认 `Inf`（帮助）vs `maxRelativeFrequency` 默认 `1.0`（XSD）；② `relocatePoles` 默认 `1` vs `false`；③ `threads` 默认 `2`（XSD）vs `-nThreads` 默认 `8`（命令行）；另 `splits` 枚举帮助文档写 `none|column|row|all`，XSD 写 `none|column|all|puzzle`。（`_readme_FittingOptions.htm`；`REA_FINDINGS.md` §2；`idemmp_fitting.htm`）

---

## 5. 导出形态：什么时候用哪个

| 形态 | 是什么 | 适用 / 限制 | 来源 |
|---|---|---|---|
| **state-space**（nodal R/C/G） | 按状态空间实现逐元件搭网表：每端口一个 0 V 源 + 参考电阻，D 用 Gd/Fd 对，每状态一个 R/C 积分器，B 用 Gx/Fx，A 的非对角项用 Gp，C 用 Gr | 与参考 PDN 网表**元件统计完全一致**（G 74400 / R 2370 / C 2340 / F 2280 / V 30）；要求无 `s·E` 项；`z0` 必须传对（PDN 是 0.1 Ω 不是 50 Ω） | `idem_replica/io/spice.py` 模块头；`README.md` |
| **laplace** | HSPICE/LTspice 行为级 `LAPLACE {V(node)} = {Y_ij(s)}`，每个 (i,j) 一个受控源；共轭极对合并成实系数二阶项 | **精确**复现任意阶模型（到写出系数的 13 位有效数字）；网表长、仿真慢、不物理；校验/回溯首选 | 同上 |
| **foster** | 对角元实现成并联 Foster 网络（RL / RLC 支路 + 电容），物理可读 | 只有满足 Foster 可实现判据（正 R/L/C 等）的条目成立；不满足者**自动回退 laplace 并在注释里说明**；非对角元永远是受控源 | 同上 |
| **HSPICE RFM**（`VERSION 200600` + S 元件 wrapper） | Synopsys 原生 Rational Function Macromodel 文本格式 | 商用 SPICE 原生支持、仿真最快、大端口数首选；**要求极点严格稳定**（`Re(p) < 0`）且**不支持 `s·E` 项**，否则直接报错 | `idem_replica/io/rfm.py` 模块头；`README.md` |
| IdEM 原生还支持 | SPICE3 / ASTAP-PowerSpice / Spectre（netlist、zero-pole、`.rfm`）/ HSPICE（netlist、Laplace、`.rfm`）/ Verilog-A / VHDL-AMS / ADS `bbn` / APLAC / Zuken；另有 common vs individual port reference、resistor synthesis（standard/CCVS/VCCS）、noise-compliant synthesis | | `REA_FINDINGS.md` §7 |

**一句话选择**：跑时域 SI/PI 波形 → RFM 或 state-space；要人读懂/教学演示 → foster；要证明「网表与拟合结果逐位一致」→ laplace。

---

## 6. 能直接上 slide 的硬数字（连测试条件一起写）

1. **30 端口 PDN，826 频点，0–2 GHz，z0 = 0.1 Ω**：IdEM 自适应收敛 order 82，绝对 RMS **7.898e-04**，**104.9 s**，`max σ = 1.000292`。（`TARGET_COMPARISON.md` §3.1、§3.2）
2. **同文件、固定 78 阶**：**1.4099e-03**，比它自己的自适应差 1.8 倍 —— 说明「怎么搜阶数」比「求解器」更决定成败。（`TARGET_COMPARISON.md` §2、§4.3）
3. **口径换算**：该文件 `rms(|S|) = 0.1742647439`，故 1e-3 **绝对** ≈ **5.738e-03 相对**。（`TARGET_COMPARISON.md` §3.1）
4. **大端口伸缩**（full grid，fixed order 40）：60 端口 1.120286e-04 / 10.3 s / 139 MB；91 端口 4.900955e-04 / 44.6 s / 305 MB；163 端口 1.207340e-04 / 112.2 s / 1136.6 MB；166 端口 1.111129e-04 / 117.8 s / 1179.1 MB —— **峰值内存 ≈ 7 MB/端口，近似线性**。（`idem_refs/REPORT.md` §3）
5. **19 端口**：adaptive order 74（10 real + 32 pairs）→ 8.108965e-04，48.6 s，74.3 MB；fixed order 80 → 1.569727e-02。（`idem_refs/REPORT.md` §0、§1）
6. **4 端口高损耗通道是硬骨头**：3.34 ns 中位群延迟、**133.6 个相位周期**（DC–40 GHz）；IdEM 最好 order 102 也只有 **3.395e-02**，离 1e-3 差 34 倍 —— 这是**数据属性**而非工具缺陷。（`idem_refs/REPORT.md` §2；`REA_FINDINGS.md` §11.1）
7. **本机 2 端口语料**（真实工程数据，非合成）：4 个文件全部 ≤1e-3，阶数 8 / 14 / 12 / 38，拟合 0.02–0.35 s。（`README.md` "Validated results"；`REA_FINDINGS.md` §11）
8. **「报告可信」的元证据**：`mod.h5` 的 `err` 与从它自己导出 Touchstone 重算的绝对 RMS **一致到 ≤5e-13**（八次运行，多为 0），`maxErr` ≤1.5e-12 —— 控制台、模型文件、导出文件是同一个数。（`idem_refs/REPORT.md` §0、§4b）

---

## 7. 比喻与新手陷阱

**7.1 五个比喻**
1. **极点 ≈ 固有谐振模式**：`p_n = −α + jω` 是「结构喜欢在 ω 处振、以 α 速率衰减」；residue `R_n` 是「这个模式从某端口被激励起来有多强」。共享极点 = 同一块板子只有一套模式，端口之间只是耦合强弱不同。
2. **VF 像调音叉**：先猜音叉（极点）摆在哪，然后**线性**调每根音量（residues，一步到位）；再按残差挪音叉位置——非线性了，所以要迭代。
3. **`σ(s)` 是影子滤波器**：给候选极点配个影子，把 `σ(s)·H(s) ≈ N(s)` 变成线性问题；影子的**零点**告诉音叉该挪到哪。
4. **Adding / Skimming 像增删乐器**：哪不准就在哪加一件（插在残差最大的频点）；听哪件根本没出声（`E_n` 太小 = spurious）就撤掉；加了不再变好就停手（stagnation ≈ 到噪声地板）。
5. **passivity 是「无源器件不能自己发电」**：`σ_max(S) > 1` 意味着这份「等效电路」某频段有增益，它已经不无源了。

**7.2 五条最容易踩的坑**
1. **把 `-tol 1e-3` 当相对误差**。IdEM 的 RMS 是**绝对** RMS（用它自己的模型复算，吻合 11 位有效数字）。换相对口径要除以 `rms(|S|)`：19 端口差 2.1 倍、30 端口差 5.7 倍，直接导致「目标没达到」或「白算一倍阶数」。（`TARGET_COMPARISON.md` §1、§5；`idem_refs/REPORT.md` §1）
2. **拿 fixed-order 结果评价工具**：同一 19 端口文件 fixed order 80 = 1.5697e-02，adaptive order 74 = 8.1090e-04，**19 倍**。报告必须写清跑的是哪条路径。（`idem_refs/REPORT.md` §1、§5）
3. **报 σ_max 不报网格**：违反值是采样最大值而非上界——同一模型 2000 点 7.2e-03、500 点 0.0。（`REA_FINDINGS.md` §11.3；`README.md`）
4. **不先查数据就怪拟合器**：数据可能本身非无源/非因果（`idem_overview.htm` 专门给了 data passivity check 与 causality check）。还有个静默大坑：Touchstone 选项行漏写 `R` 就被当 50 Ω——PDN 实际 0.1 Ω，误读造成 mean|ΔS| **5.85e-02**、max **2.0016**（对信号 rms 0.1743 是 ~34% 误差，且数值仍在 [−1,1] 内，看着很合理）。（`idem_refs/REPORT.md` §4a）
5. **指望 pole-residue 搞定大延迟通道**：133.6 个相位周期意味着要几百根极点才可能到 1e-3，正解是先提 bulk delay、拟残余、再把延迟乘回去。另外 `enforceDC` 只在数据里**真有 f=0 点**时生效，没有就先跑 `idemmp_dc` 做 DC 外推。（`REA_FINDINGS.md` §11.1；`idemmp_fitting.htm`；`idem_mpbatch.htm`）

---

## 8. 「文档未覆盖」清单（讲之前需另找资料）

- IdEM 的**机构/作者归属**（Politecnico di Torino、Grivet-Talocia）—— 仓库无一手依据，只有 Dassault Systèmes Deutschland 的版权行。
- `idem.exe` 的具体角色 —— 只确认它是 Qt 程序、含 `IdEM`、不含 `idemmp`/`OptionsFittingSchema`；官方帮助页只描述 GUI Control Center，没点名该可执行文件。
- 各阶段**精确的 SK 迭代记账**与 skimming 能量公式系数 —— `REA_FINDINGS.md` §8 明确标为 **(inferred)**（数字编译进二进制）。
- `splits=column/all/puzzle` 的实测行为、`dum.h5`/`mod.h5` 容器格式细节 —— `REA_FINDINGS.md` §8「Deliberately out of scope」。
