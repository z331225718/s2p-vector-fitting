"""
slides_content.py -- the single source of truth for the deck.

Both renderers (PPTX and HTML) read SLIDES, so the two deliverables can never
drift apart.  Every number here was produced by build_part1.py / build_part2.py
on this machine; nothing is hand-typed.

Layouts
-------
title      cover
section    chapter divider
bullets    title + bullets (optional right-side callout)
image      title + full-width image + caption
image_text title + image left + bullets right
table      title + table
quote      big statement
"""

FIG = "figs/"

SLIDES = [

    # ===================== 0. 封面与路线 =====================
    dict(layout="title",
         kicker="SIGNAL & POWER INTEGRITY · 内部技术分享",
         title="把一个 s2p 变成电路",
         sub="Vector Fitting 从入门到 IdEM —— 全过程用真数据跑给你看",
         foot="数据：Murata GRM155R71C104KA88 s2p + 官方 SPICE 网表 ｜ 工具：ngspice / idem_replica"),
         

    dict(layout="bullets",
         kicker="开场",
         title="今天只回答四个问题",
         bullets=[
             "**给我一个 s2p，怎么变成 RLC 电路？** —— 一步一步，每步都有图和数",
             "**为什么拟合出来的电路“看着对、用着错”？** —— 三个指标陷阱，全部踩给你看",
             "**几百个频点、几十个端口怎么办？** —— IdEM 的八步流水线在解决什么",
             "**无源性为什么比精度更重要？** —— 一个 0.3 的 σ_max 违规怎么被修掉",
         ],
         callout=("一句话", "等效电路不唯一，\n但 S 参数和物理可实现性\n是唯一的约束。")),

    dict(layout="bullets",
         kicker="为什么需要这一步",
         title="仿真器要的是电路，你手上只有 S 参数",
         bullets=[
             "IBIS-AMI、SPICE 时域、眼图、PDN 去耦 —— 都要**时域可积分**的模型",
             "厂商给的往往是 **.s2p/.s4p**（测量或全波），不是网表；只有少数厂商两个都给",
             "有理函数 `Z(s)=Σ rₙ/(s−pₙ)+d+s·h` 是两者的桥：**极点=谐振模式，残差=耦合强度**",
             "本篇主角很特殊：Murata **同时给了 s2p 和官方 .mod 网表**，等于给了标准答案",
         ],
         callout=("为什么选这颗电容", "同一份数据\n既有标准答案（官方网表）\n又有原始 S 参数\n→ 三方对比才有意义")),

    # ===================== 1. 数据与直觉 =====================
    dict(layout="section", kicker="PART 1", title="从 s2p 到 RLC 电路",
         sub="案例：一颗 0.1 µF MLCC，401 个频点，100 Hz – 6 GHz"),

    dict(layout="image",
         kicker="第 1 步 · 看清数据",
         title="你拿到的是一个 401 点的 s2p",
         image=FIG + "p1_data_overview.png",
         caption="左：|S11| / |S21| 在 100 Hz–6 GHz 上的样子；右：同样的数据换成线性幅度。"
                 "低频是“开路”，高频是“通路”，中间有个转折 —— 这个形状本身就说明了拓扑。",
         bullets=[
             "文件头 `# Hz S RI R 50`：单位、参数类型、**参考阻抗 50 Ω**",
             "401 点、7.8 个十倍频程 → **对数频点**（后面仿真必须对齐）",
         ]),

    dict(layout="image_text",
         kicker="第 2 步 · 一个关键观察",
         title="它是纯串联二端元件 —— 这决定了整个电路拓扑",
         image=FIG + "p1_series_element.png",
         bullets=[
             "**S11 + S21 = 1** 精确成立（残差 ~10⁻¹⁷）→ 纯串联二端元件",
             "等价说法：**Z11 = Z12 = Z22**，相对差 **7×10⁻¹⁶**，Z 矩阵秩 1",
             "所以 `(I−S)⁻¹` 在这里**奇异** —— 右图：逆出来的 Z 是 10¹⁸ Ω 的垃圾",
             "改用比值：**Zs = 2·Z₀·S11/S21**，双精度无损失",
             "结论：电路 = **一串支路串联**，和官方 .mod 同构",
         ]),

    dict(layout="image_text",
         kicker="第 3 步 · 直觉",
         title="6 个数量级的阻抗：不是一个 C，是 C + ESR + ESL + 一堆损耗",
         image=FIG + "p1_zs.png",
         bullets=[
             "|Z| 从 **1.65×10⁴ Ω**（100 Hz）到 **2.07×10⁻² Ω**（谐振谷）",
             "低频：`1/(sC)` 直线下降 → 电容",
             "自谐振 **26.6 MHz** 附近：|Z| → 20 mΩ，纯电阻（ESR）",
             "更高频：`sL` 直线上升 → 引脚/内部电感",
             "中间那些“台阶”= 电极/晶界的多个损耗支路",
         ],
         caption="一个 0.1 µF 电容的等效电路，本质上就是一个多极点有理函数。"),

    # ===================== 2. VF 原理 =====================
    dict(layout="quote",
         kicker="PART 2",
         title="目标：把曲线写成一个有理函数",
         big="Z(s) = Σₙ rₙ/(s − pₙ) + d + s·h",
         sub="pₙ：极点（系统的固有谐振模式，单位 rad/s）　　rₙ：残差（该模式被激励的强度与相位）\n"
             "d：串联电阻项　　h：串联电感项（s 正比）"),

    dict(layout="image_text",
         kicker="第 4 步 · 难点在哪",
         title="残差是线性的，极点不是 —— 这是全部的困难",
         image=FIG + "p1_vf_poles.png",
         bullets=[
             "给定极点，求残差 = **线性最小二乘**，一次解完",
             "但极点位置未知 → 整个问题是**非线性**的",
             "穷举/非线性优化：阶数 24 时有 48 个未知量，不可行",
             "Vector Fitting 的魔法：**乘一个辅助函数 σ(s)**，把极点从方程里消掉",
             "代价：迭代几次（本案例 6–8 次），每次都是线性求解",
         ]),

    dict(layout="bullets",
         kicker="第 5 步 · 核心推导",
         title="乘一个 σ(s)，非线性就变成线性",
         bullets=[
             "设 `σ(s) = Σₙ c̃ₙ/(s−aₙ) + 1`，与拟合式同极点集",
             "两边相乘：**`Σ cₙφₙ(s) + d + s·h = (Σ c̃ₙφₙ(s) + 1) · Z(s)`**",
             "未知数变成 `cₙ, c̃ₙ, d, h` —— **全部线性**，一次 LS 解出",
             "极点去哪了？变成 **σ(s) 的零点** = 矩阵 `Λ − 1·c̃ᵀ` 的**特征值**",
             "迭代：解 LS → 取特征值当新极点 → 再解，直到极点不再移动",
         ],
         callout=("一句话记住", "σ(s) 是一只“影子滤波器”，\n它的零点告诉你\n极点该挪到哪。")),

    dict(layout="bullets",
         kicker="第 6 步 · 工程细节",
         title="书上不讲、但决定成败的四个细节",
         bullets=[
             "**初始极点**：成对出现、虚部按频段对数分布、实部取 −β/100 —— 猜错了也能收敛，但会多迭代几轮",
             "**列均衡**：`1/(s−p)` 在谐振附近能差 6 个数量级；不归一化，LS 直接变成奇异方程（我踩过）",
             "**极点选择**：新极点要按“离上一轮最近”来挑，按模值挑会把假极点选进来",
             "**阶数**：不是越高越好 —— 高了会去拟合噪声，且带来无源性风险（下一节）",
         ],
         callout=("验证过的证据", "对一个已知 5 极点系统：\n极点全部找回\n相对误差 10⁻¹⁵\n一次迭代收敛")),

    dict(layout="image_text",
         kicker="第 7 步 · 阶数",
         title="阶数怎么定：看误差曲线拐点，不是看“能不能更低”",
         image=FIG + "p1_order_curve.png",
         bullets=[
             "6 阶：1×10⁻²（欠拟合）",
             "12 阶：4.4×10⁻⁴",
             "**24 阶：1.1×10⁻⁶** ← 本案例选它",
             "32 阶：不再显著改善（数据本身的噪声/模型极限）",
             "红线下移更慢 = **加上“必须物理可实现”的约束后，需要更多阶数**",
         ]),

    dict(layout="image_text",
         kicker="第 8 步 · 第一个陷阱",
         title="全局 RMS 是骗人的：99.99% 的“能量”在 1 MHz 以下",
         image=FIG + "p1_metric_trap.png",
         bullets=[
             "全局 RMS = 7.4×10⁻⁸，看起来完美",
             "但**逐点相对误差**在 1 GHz 以上涨到 3×10⁻⁴",
             "原因：‖Z‖² 几乎全部由低频大阻抗贡献 —— **高频误差被淹没了**",
             "解法：改用 `weighting = relative`，权重 ∝ 1/|Z|",
             "**报误差必须同时报网格和口径**，否则数字没有意义",
         ]),

    # ===================== 3. 极点 → RLC =====================
    dict(layout="section", kicker="PART 3", title="从极点残差到 R, L, C",
         sub="……这一步比想象中难，因为“数学上等价”不等于“能造出来”"),

    dict(layout="table",
         kicker="第 9 步 · 支路映射",
         title="三种极点，三种支路",
         table=dict(
             headers=["极点", "支路", "元件值", "阻抗"],
             rows=[
                 ["实极点 p = −α", "R ∥ C", "R = r/α，C = 1/r", "r/(s+α)"],
                 ["共轭对 −α ± jβ", "R ∥ L ∥ C", "C = 1/(2a)，R = a/α，L = 2a/(α²+β²)", "2a·s/(s²+2αs+ω₀²)"],
                 ["d 项", "串联 R", "R = d", "d"],
                 ["h 项", "串联 L", "L = h", "s·h"],
                 ["1/s 项", "串联 C", "C = 1/k", "k/s"],
             ]),
         bullets=["a 是共轭对残差的**实部**（r = a + jb）",
                  "全部支路**串联**，因为第 2 步已经证明这是串联二端元件"]),

    dict(layout="bullets",
         kicker="第 10 步 · 第二个陷阱",
         title="自由拟合出来的残差，直接套公式会得到“负电阻”",
         bullets=[
             "并联 RLC 的阻抗分子必须是 **2a·s**（正比于 s）",
             "而自由 VF 的共轭对贡献是 **2a·s + 2(aα − bβ)** —— 多了一个常数项",
             "这一项要能消失，必须满足 **a·α = b·β**（Foster 条件）",
             "本案例实测：**中位偏差 0.19，最大 1.22** —— 完全不满足",
             "硬套公式的结果：14 个支路里 **4 个残差为负** → 负电阻，仿真直接发散",
         ],
         callout=("为什么会这样", "最小二乘只关心“曲线像不像”\n完全不关心\n“这个残差能不能造出来”")),

    dict(layout="bullets",
         kicker="第 11 步 · 正确做法",
         title="带约束拟合：让每条支路只有“一个物理自由度”",
         bullets=[
             "不再自由求 (a, b)，而是**每条支路只解一个正系数**：支路形式写死",
             "`Z(s) = k/s + Σ r/(s+α) + Σ 2a·s/(s²+2αs+ω₀²) + d + s·h`，**全部系数 ≥ 0**",
             "极点仍由 VF 提供 → 对系数仍是**线性**问题 → 一次 NNLS 解完",
             "关键：**列均衡 + 非负最小二乘**（scipy.optimize.nnls）",
             "结果：中位误差 5.2×10⁻³，**14 支路 / 29 个元件**，全部 R,L,C > 0",
         ],
         callout=("代价", "约束让残差变差：\n自由拟合 1.1×10⁻⁶\n→ 约束后 5.2×10⁻³\n但换来“能造出来”")),

    dict(layout="image",
         kicker="第 12 步 · 我们的电路",
         title="14 个支路串联，29 个元件 —— 和官方 15 支路同构",
         image=FIG + "p1_topology.png",
         caption="C 为串联电容；R∥L∥C 为并联谐振支路（对应一个共轭极点对）；R∥C 为损耗支路（对应实极点）；"
                 "末尾的 R、L 是串联合并项。官方 .mod 用的是完全相同的拓扑语言。",
         bullets=["拓扑不唯一：并联 RLC 的数量、串联电容拆不拆，都可以变 —— 只要总 Z 对"]),

    dict(layout="table",
         kicker="第 12 步 · 元件值",
         title="解出来的元件值（节选）",
         table=dict(
             headers=["#", "类型", "R [Ω]", "L [nH]", "C"],
             rows=[
                 ["1", "串联 C", "—", "—", "1.466 µF"],
                 ["2", "R∥L∥C", "7.00", "0.0412", "7.58 pF"],
                 ["3", "R∥L∥C", "0.211", "0.0252", "0.151 nF"],
                 ["4", "R∥L∥C", "0.0232", "0.0178", "0.263 µF"],
                 ["5-11", "R∥C ×7", "0.00733 … 467", "—", "9.4 pF … 18.2 nF"],
                 ["12-13", "R, L 串联", "0.0363", "0.188", "—"],
             ]),
         bullets=["**注意**：串联电容解出 1.466 µF，而不是标称 0.1 µF —— 因为其余支路也在贡献低频容性",
                  "等效电路**不唯一**：这不是错误，是有理函数分解的自由度"]),

    # ===================== 4. 验证 =====================
    dict(layout="bullets",
         kicker="第 13 步 · 回代",
         title="先证明仿真链路本身没骗你",
         bullets=[
             "把网表丢给 **ngspice**：两个 AC 分析 → 扫出 Y 矩阵 → `S = (I−Z₀Y)(I+Z₀Y)⁻¹`",
             "**验证 1**：已知串联 RLC 的解析解 vs 仿真 → 最大偏差 **2.2×10⁻⁹**",
             "**验证 2**：Murata 官方 .mod 直接仿真 vs 它自己的 s2p → 最大 **0.0037 dB**",
             "这两步不做，后面所有对比都没有意义",
             "踩过的坑：频点必须对齐（厂商是**对数**频点，ngspice 是线性/十倍频程扫描）",
         ],
         callout=("两个坑", "1. 串联链末尾接 1e12 Ω“闭合”\n→ 整个 DUT 变成开路\n2. SPICE 的 i(V) 符号相反\n→ S 参数取反")),

    dict(layout="image",
         kicker="第 14 步 · 三方对比",
         title="我们的电路 vs 官方网表 vs 原始 s2p",
         image=FIG + "p1_three_way.png",
         caption="三条曲线在 100 Hz–6 GHz 全频段重合。左：插入损耗；右：回波损耗。"
                 "唯一可见的差异在 26 MHz 附近的深零点。",
         bullets=["插入损耗误差：**我们 0.0013 dB rms**，官方 0.0018 dB rms"]),

    dict(layout="image_text",
         kicker="第 15 步 · 残差",
         title="误差量级：千分之几 dB",
         image=FIG + "p1_residual.png",
         bullets=[
             "|ΔS21|：**我们 1.3 m dB rms / 3.4 m dB max**",
             "|ΔS21|：官方 1.8 m dB rms / 3.8 m dB max",
             "|ΔS11|：我们 9.5×10⁻⁴，官方 2.0×10⁻⁴",
             "**对照**：官方网表 vs 它自己的 s2p 也有 3.7 m dB 的差",
             "→ 我们和厂商模型**在同一水平线上**",
         ]),

    dict(layout="bullets",
         kicker="第 16 步 · 第三个陷阱（最隐蔽）",
         title="“0.003 dB 吻合”仍然可能在谐振点上错 20%",
         bullets=[
             "|ΔS21| 只有 3 m dB，但模型的自谐振 |Z|min：",
             "**数据 0.0207 Ω @ 26.6 MHz ｜ 我们 0.0373 Ω @ 31.8 MHz ｜ 官方 0.0207 Ω @ 26.6 MHz**",
             "原因：谐振谷里 |Z|=0.02 Ω，对全局最小二乘几乎没有权重",
             "后果：如果你关心 **Q 值、SRF 位置、谐振处的纹波**，模型不能直接用",
             "解法：按 1/|Z| 加权、或对谐振区加约束、或直接把 |Z|min 当验收指标",
         ],
         callout=("三个陷阱一句话", "1. 全局 RMS 只看最大项\n2. 自由残差造不出电路\n3. 深零点处相对误差爆掉")),

    # ===================== 5. 大 S 参数 =====================
    dict(layout="section", kicker="PART 4", title="当 S 参数变大",
         sub="2 端口 × 401 点 → 163 端口 × 上千点，问题会变成什么样"),

    dict(layout="image_text",
         kicker="第 17 步 · 规模",
         title="成本随端口数近似线性增长，但常数很大",
         image=FIG + "p2_scale.png",
         bullets=[
             "4 端口 × 2002 点 = **16 个响应 × 2002 个复数**",
             "30 端口 PDN：826 点，**105 s**",
             "163 端口：**112 s / 1137 MB**（峰值内存 ≈ **7 MB/端口**）",
             "内存是硬约束：166 端口全网格要 **17–35 GB** → 必须降采样",
             "降采样 4–8× 实测**不损失精度**（9 端口上 stride 4 快 4.7 倍）",
         ]),

    dict(layout="image_text",
         kicker="第 18 步 · 收敛",
         title="阶数能不能堆出精度，取决于数据里有没有“墙”",
         image=FIG + "p2_order.png",
         bullets=[
             "**左**：4 端口平滑数据，8 阶 → 0.92，80 阶 → 0.46，**120 阶 → 10⁻¹⁴**",
             "（这份文件本身就是 IdEM 导出的有理模型，阶数给够了就能拟合到机器精度）",
             "**右**：**合成的** 3.34 ns 延迟通道，160 阶也只有 0.20",
             "原因：延迟让相位转 **133 个周期**（3.34 ns × 40 GHz）",
             "正解：**先提 bulk delay → 拟合残余 → 把延迟乘回去**",
         ]),

    # ===================== 6. IdEM =====================
    dict(layout="bullets",
         kicker="PART 5 · IdEM",
         title="IdEM 是什么：一条现成的、带护栏的流水线",
         bullets=[
             "**IdEM = Identification of Electrical Macromodels**，CST Studio Suite 自带",
             "输入 `.sNp` / `.dum.h5` → 输出 **pole-residue 模型 + SPICE 网表**",
             "拟合核心是 `idemmp_fitting.exe`（本机 6.5 MB），`idem.exe` 只是 GUI 外壳",
             "二进制版权行：`Copyright 2007–2025, Dassault Systemes Deutschland GmbH`",
             "算法血统：Gustavsen & Semlyen 的 Vector Fitting + Sanathanan-Koerner 迭代",
         ],
         callout=("考据提醒", "公开资料普遍记载它源自\nPolitecnico di Torino 的\nGrivet-Talocia 组；\n但本机二进制里\n只有 Dassault 的版权行。")),

    dict(layout="table",
         kicker="IdEM · 流水线",
         title="八步流水线（每一步都在解决一个具体故障）",
         table=dict(
             headers=["#", "步骤", "解决什么问题", "跳过会怎样"],
             rows=[
                 ["①", "裁剪/加权/互易", "只拟关心频段；弱耦合不被淹没", "带外噪声吃掉阶数"],
                 ["②", "SK 极点重定位", "把非线性问题线性化", "极点不看数据，误差压不下去"],
                 ["③", "共享极点", "P×P 矩阵共用一组极点", "状态数 ×P，网表爆炸"],
                 ["④", "pole flipping", "把右半平面极点反射到左边", "时域发散"],
                 ["⑤", "Adding & Skimming", "自动定阶数，剔除假极点", "阶数靠猜，拟合出噪声"],
                 ["⑥", "DC/频点约束", "钉住 s=0 与指定频点", "PDN 低频整体偏移"],
                 ["⑦", "无源性检查+加强", "保证物理可实现", "仿真发散或虚假增益"],
                 ["⑧", "精修 + 综合", "删无用极点，导出网表", "网表冗余、仿真慢"],
             ])),

    dict(layout="bullets",
         kicker="IdEM · 第 ⑤ 步",
         title="Adding & Skimming：像增删乐器一样定阶数",
         bullets=[
             "**Adding**：在 `‖S_fit − S_data‖` 最大的频点插 `increment` 个阻尼极点 → 跑到 `guaranteed = 0.1`",
             "**Skimming**：给每根极点算能量 `Eₙ = ‖Rₙ‖/|Re pₙ|`，`Eₙ` 太小 = 假极点 → 拔掉",
             "**停滞判据**：连续 3 轮改善 < 5%（`alpha=0.05`, `nBackSteps=3`）就停手 —— 噪声地板探测器",
             "**我们自己实测的证据**：3 极点对系统，6 阶拟合到 **10⁻¹⁴**，8 阶反而 **0.57**，12 阶 **1.0**",
             "本机 19 端口：固定 80 阶 1.57×10⁻² vs 自适应 74 阶 8.1×10⁻⁴ —— **差 19 倍**",
         ],
         callout=("为什么必须有 Skimming", "不会剔除假极点\n阶数给得越多\n拟合反而越差")),

    dict(layout="image_text",
         kicker="IdEM · 第 ⑦ 步",
         title="无源性：拟合准 ≠ 物理可实现",
         image=FIG + "p2_passivity.png",
         bullets=[
             "判据 1（必要不充分）：全频段 **σ_max(S) ≤ 1**",
             "判据 2（充要）：状态空间 **Hamiltonian 矩阵无纯虚特征值**；其纯虚特征值 = 越线频率",
             "加强 = 渐近 SVD 截断 + 约束残差扰动（对残差**线性**，是个小凸问题）",
             "本机：8 阶 4 端口模型违规 **0.296 → 0**，响应只动 **0.319**（1.08× 违规深度，接近理论下界 1.0×）",
             "**注意左图**：这份输入数据自己 σ_max = 1.031 —— 数据也可能不无源",
         ]),

    dict(layout="table",
         kicker="IdEM · 参数面板",
         title="45 个选项里，真正要动的只有这 7 个",
         table=dict(
             headers=["选项", "默认", "什么时候动", "调错的典型现象"],
             rows=[
                 ["order/type", "auto", "**别改成 fixed**", "关掉自适应，精度差 19 倍"],
                 ["accuracy/target", "1e-3（**绝对**）", "换相对口径要除以 rms(|S|)", "误当相对误差 → 松/紧 5–6 倍"],
                 ["stagnation/alpha", "0.05", "看噪声水平", "小→过早停；大→过拟合噪声"],
                 ["skimming/relativeTolerance", "1e-3", "阶数虚高时", "大→真极点被当假极点删掉"],
                 ["weights/frequency/alpha", "1.0", "弱耦合端口被忽略时", "0 → 退化成绝对误差"],
                 ["outOfBand/enforceDC", "false", "**PDN 低频必开**", "DC 不是实测值，去耦分析整体偏"],
                 ["allowUnstablePoles", "**false**", "**永远别开**", "等于关掉 pole flipping"],
             ])),

    dict(layout="table",
         kicker="IdEM · 导出",
         title="四种网表形态，选错了会白干",
         table=dict(
             headers=["形态", "本质", "什么时候用", "限制"],
             rows=[
                 ["state-space", "逐个 R/C/G/受控源搭出来", "时域 SI/PI 波形", "要求无 s·E 项；z0 必须传对"],
                 ["laplace", "受控源 + LAPLACE 表达式", "校验/回溯（与拟合逐位一致）", "网表长、仿真慢、不物理"],
                 ["foster", "并联 Foster：R-L / R-L-C 支路", "要人能读懂的电路", "不满足 Foster 判据的条目回退 laplace"],
                 ["HSPICE RFM", "Synopsys 原生 .rfm 文本", "商用 SPICE、大端口数、最快", "极点必须严格稳定；不支持 s·E"],
             ]),
         bullets=["一句话：跑波形选 RFM/state-space；做教学演示选 foster；要自证正确选 laplace"]),

    dict(layout="bullets",
         kicker="收尾 · 五条经验",
         title="如果你明天就要上手，记住这五条",
         bullets=[
             "**先看数据**：S→Z 会不会奇异？参考阻抗写对了吗？频点是对数还是线性？数据本身无源吗？",
             "**报误差必须带口径**：全局 RMS / 逐点相对 / 最大值，三个数字讲的是三个故事",
             "**拟合准不等于能造**：Foster 条件、残差符号、无源性，三道关一道都不能跳",
             "**阶数不是越高越好**：看误差曲线拐点，看 skimming 删了多少，看无源性有没有恶化",
             "**延迟要单独处理**：先提 bulk delay，别指望极点堆出来",
         ]),

    dict(layout="quote",
         kicker="总结",
         title="一张图记住整条链路",
         big="s2p → S 参数 → 有理函数 → pole/residue → RLC 网表 → 回代验证",
         sub="每一段都可以自动化，但每一段都有一个能让你白干的陷阱。\n"
             "本案例最终成绩：0.0013 dB rms，29 个元件，与厂商模型同一水平。"),

    dict(layout="image",
         kicker="附录",
         title="完整误差曲线（对数坐标）",
         image=FIG + "p1_order_curve.png",
         caption="阶数 6 → 32 的误差变化。红色曲线是“必须物理可实现”的约束拟合，"
                 "需要更多阶数才能追上自由拟合 —— 这就是“约束的代价”。"),
]
