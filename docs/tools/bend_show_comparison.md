# Bend Show 扳手 2：拆解与工具盒对比

日期：2026-12-11。证据类型：**本页为源码静态审查**；不把读取到的实现当作已完成角色镜头验收，不做未测量的性能排名。当前项目 README 的“8 个工具”不是实际库存，本次以 `maya_toolkit/tools/` 的当前实现为准。

## 1. 结论：值得补进来，但不宜替换现有工具

Bend Show 最有价值的增量是 **“已有 FK 动画 → 可编辑的 C/S 链轮廓 → 实时随动与手摆精修 → 回到原 FK 的交接”**，不是又一个普通 sin 波浪脚本。它适合尾巴、触须、飘带、脖颈等链状控制器；并不替代碰撞动力学、mesh 修型、FBX 导出或曲线修复。

本次入库原则：保留第三方完整载荷与来源；本地修改只涉及 `bend_show_account.py` 的 `Login.active`、`restore` 两个符号，**几何、动画拟合、解算和交接算法不改**。这不是作者签发的授权，也不意味着获得第三方载荷的公开再分发许可。载荷位于本地忽略目录，正式框架仅封装 `inventory/status/open_ui`，业务操作仍由原 UI 完成，不虚构已验证的业务 API。

## 2. 实现分层

载荷基准目录：[`tools_closed_source_pool/01_animation/bend_show_banshou2/vendor/`](../../tools_closed_source_pool/01_animation/bend_show_banshou2/vendor/)。下表路径均相对该目录；这部分载荷不随普通 Git 提交发布。

| 层 | 真实实现与入口 | 已读到的行为 |
| --- | --- | --- |
| 启动与依赖 | `tools/start_banshou2.py:prepare`；`tools/core_start_banshou2.py:prepare`；`src/banshou2/runtime_dependencies.py:setup` | 恢复账户状态，装入 `src` 和 Windows/对应 CPython 的 NumPy，加载 Maya 节点插件，打开 dock 面板。不是纯单文件脚本。 |
| FK 安装 | `src/banshou2/control_chain.py:758 install` | `c`/`key_shape` 两种安装；至少两个不同控制器、根到梢顺序、重复归属与尾端验证；收集依赖动画及祖先键位；建立本地控制/求解连接。 |
| 轮廓数学 | `src/banshou2/contour_fit.py:11 basis, 37 _minimize, 75 fit` | 使用 3/5/7 次奇谐波基；有限记忆 BFGS + 回溯拟合；弯曲、偏置或段长比例变化才重新拟合，S 拖动利用缓存系数。不能据此声称实际拖动一定更快。 |
| 回卷与端点 | `src/banshou2/endpoint_curl.py:59 _project, 138 apply_many` | 长度加权的方向平衡、正交材质框架、横向端点误差检查；迭代与工作量有上限。小规模单批可调用 native 路径，不可用时存在 NumPy 回退。 |
| 恢复原姿势 | `src/banshou2/key_shape_fit.py:240 fit, 316 write_editable_reference, 344 write_shape` | 将观测 FK 姿势还原为可编辑 bend/S/roll，并保留离模型细节；有原关键帧、区间内姿势及两侧速度探针。 |
| 实时随动 | `src/banshou2/realtime_follow.py:13 STATIONS, 47 source_curve, 92 field` | 11 个有限历史站点，在当前材质空间读取父级历史；可调延迟、速度、轴向运动增益；对旋转动画层/约束驱动和单独时间重映射存在明确拒绝分支。它不是通用刚体/布料模拟器。 |
| 智能交接 | `src/banshou2/integer_handoff.py:99 fit`；`weighted_handoff.py:fit_span` | 位置/速度双容差，保护原作者姿势，用原生加权 Bézier 切线和局部补键逼近；不是简单全场景 `bakeResults`。 |
| 独立交接文件 | `src/banshou2/isolated_handoff.py:108 _run_worker, 136 handoff_to_file` | 快照后用独立 mayapy 计算，检查 `complete`、组数与输出文件；禁止覆盖已存在目标；完整结果才发布；可在新 Maya 打开副本，保留当前镜头。 |
| 账户与本机密钥 | `tools/bend_show_account.py`、`bend_show_license.py`、`bend_show_native.py`、`bend_show_core.dll` | 账户/文件签名/设备证明/原生 session 检查与主要 Python 功能分层。当前本地模式不生成许可证、不更改系统时钟、不联系购买服务器。 |

**重要边界**：大量模块名含 `candidate` 是作者命名，不表示它们都没被当前入口调用；反过来，存在模块也不证明所有路径在当前 Maya 版本均可靠。上述 DLL 仅按 Python 导出调用契约审查，未对其全部原生实现反编译。

## 3. 与现有工具的具体比较

| 工具盒已有工具 | 重叠/不同点 | 哪个场景选谁 |
| --- | --- | --- |
| [`bh_wave_it`](../../maya_toolkit/tools/bh_wave_it/contracts.py) | `values()` 按选序计算 `sin`，可写旋转、位移、自定义标量；C/S 预设是频率和相位参数。Bend Show 是几何链形与端点/长度约束，不是相同算法。WaveIt 的只读 `plan()` 明确拒绝引用、锁和外部驱动，返回每个 plug 的 before/value。 | 临时、多对象、非链状标量波浪优先 WaveIt；需要连续 FK 轮廓、尾端与原动画还原优先 Bend Show。不能把 WaveIt 原位替成新算法而保持旧参数语义。 |
| [`overslapper`](../../maya_toolkit/tools/overslapper/settings.py) | 已有旋转/位移延迟、刚度分组、循环、过冲、风、动画层 replacer/additive/deleteall 与预设；Bend Show 强项是链轮廓和手摆精修的统一上下文。 | 单纯延迟、风、过冲或动画层工作优先已有实现；需要对同一条链持续改 C/S 造型再随动，Bend Show 更贴题。两者参数不是一一映射，不能无标定叠加。 |
| [`spring_magic_v3_5a`](../../maya_toolkit/tools/spring_magic_v3_5a/tool.py) | 已有 spring/twist/tension/inertia/extend、subdivision、capsule/plane/wind collision、pose_match 与控制器 bake。Bend Show 的有限历史随动不等价于碰撞弹簧。原 spring 正常模式可能切掉区间 keyable 通道键，适配器要求 `allow_key_cleanup=True` 明示。 | 要碰撞/惯性/弹簧选 Spring Magic；要明确的美术 C/S 形与手摆保护选 Bend Show。Spring Magic 当前描述明确保留 PyMel/真实 GUI 待验收边界，不能仅“已注册”就列为全面实测。 |
| [`keyframe_overlap`](../../maya_toolkit/tools/keyframe_overlap/tool.py) | create/bake 两阶段、方向/位置模式、distance/dynamic/offset；预检限制唯一非实例 transform、cm/deg、六轴可写，并拒绝外部约束/动画层。Bend Show 更复杂地处理原驱动和姿势恢复，但不能凭此保证任意 Rig 都支持。 | 简单受控对象上的延迟可用已有工具；带原 FK 关键姿势的链式可编辑效果可评估 Bend Show。当前 Overlap 机型检测/约束均应先预检，不绕过其保护去套用。 |
| [`shape_animation_tool`](../../maya_toolkit/tools/shape_animation_tool/tool.py) | 处理 mesh 的成对 blendShape 目标、雕刻与修型键、UUID 会话；Bend Show 的“造型”是控制链轮廓，处理对象不同。 | 动画后网格穿插/轮廓局部修型选 SAT；尾巴/触须链姿势选 Bend Show。可以“链动画完成后修网格”，但此组合尚未本次实测。 |
| [`base_overrig_v9_0`](../../maya_toolkit/tools/base_overrig_v9_0/tool.py) | 原 MEL 套件的公开 procedure 白名单与参数类型封装；目的是额外 Rig 操作，不可因名字含 Rig 就判定能替代 Bend Show 的轮廓拟合。已有适配器对 Undo-disabled motion trail、optionVars、插件和静默 catch 已提示。 | 具体 Rig/轨迹/辅助控制任务按其 catalog 选择；Bend Show 负责特定链流程。二者共同改变驱动图时必须分别检查 ownership，不能同时接管同一 FK 通道。 |
| [`fix_rotation_winding`](../../maya_toolkit/tools/euler_winding/tool.py) | 明确修 360° 整数倍数值跳变，扫描/修正分离、可限定轴和时间段、保留切线类型；Bend Show 的 Bézier 拟合不是通用 winding 修复。 | 交接后若出现实际数值跳变，再对交接产物的指定旋转曲线扫描；不要默认对所有高转速键做修复，艺术性整周旋转可能被误处理。 |
| [`export_sets_to_fbx`](../../maya_toolkit/tools/fbx_export/tool.py) | 已有 objectSet 批量输出、命名、FBX 版本、轴向、蒙皮/shape、烘焙设置；Bend Show 交接输出的是 `.ma/.mb` 场景，不是 FBX 资产交付。 | 先完成并核对原 FK 交接，再对需要的集合导出 FBX；当前仅为合理候选配方，不称 workflow_checked。 |

## 4. 最值得借鉴的设计

1. **先定义几何不变量，再做滑块**：段长、端点横向误差、正交框架与工作量预算都可机器检查。将来若扩充自己的 WaveIt，应加一个独立的“链轮廓”模式，而不是偷偷改变旧 `values()` 行为。
2. **原姿势与少量美术参数分离**：`key_shape_fit` 的 source guards、边界速度探针和保留细节，比“整段覆盖旋转”更适合改已有动画。可借鉴接口概念；提取第三方实现前单独核对许可，不把第三方代码改名伪装为自研 core。
3. **智能 bake 必须验证实际 FK 结果**：`control_chain.require_native`/`_deliver` 包含连接一致性和原生结果校核；不只看拟合曲线误差。自己的 overlap/reduction 工具可复用这一测试思想：世界空间位置/方向误差 + 作者 guard 帧 + 半帧/区间速度。
4. **交接是文件事务，不是假装 Undo**：独立 worker、临时输出、完整性标记、拒绝覆盖、再打开副本，值得用于高风险批量烘焙/导出。代价是进程时间、磁盘空间和插件依赖；未跑同镜头 benchmark，不宣称更快。
5. **持有对象身份与连接 ownership**：安装检查 UUID、禁止重复归属、交接拒绝新增的非自有子对象/改变的原连接，比按名字大范围删除节点稳妥。工具盒现有 Spring/SAT/Overlap 已有类似 owned session，宜统一记录协议，不重复造第三种 session 管理器。
6. **轮廓参数的可打键 UI**：原面板给 bend/S/roll 等属性提供 key/删键、选择集、轮廓、随动、交接串联。可学习任务导向 UI，不必把所有内部 `candidate` 函数暴露成 Agent 工具。

## 5. 工具盒现有架构更好的地方

- `BaseMayaTool`、JSON Schema、结构化 `ToolResult` 与读写分离，便于 Agent 查参数、批处理和 dry-run；Bend Show 原 UI 内部函数不构成稳定公开自动化协议。
- WaveIt、Overlap 等适配器对不适用的场景给明确预检错误，通常比强行接管通道更容易预测；限制更严不等于功能更差。
- Spring Magic 的碰撞模型、SAT 的 mesh 修型和 FBX 输出是独立专长，不能用一个“扳手”大工具替换。
- 当前项目的候选/已验收标记与按工具验证范围比“按钮能开=全面可用”更诚实。新接入应保留这个优点。

## 6. 组合建议与验收门槛（设计建议，未声称本次实测）

| 候选流程 | 前提与门槛 | 不应做的事 |
| --- | --- | --- |
| Bend Show → 原 FK 交接 → winding 扫描 | 先核对原 FK 的 world transforms、作者键、时间范围；只对真实异常点修复，并检查整周转动意图。 | 在仍接管的原 FK 通道上强行修 curve。 |
| Bend Show → 原 FK 交接 → FBX 导出 | 交接副本保存/重开，检查需要的插件已去除或可用；再在实际目标 DCC/引擎重导入比对。 | 把 `.ma/.mb` 保存成功当成 FBX 下游通过。 |
| Bend Show → SAT mesh 修型 | 拷贝场景，确认 SAT 拾取的是目标 mesh，进入雕刻后必须 `end_sculpt`；重开检查持久化。 | 把链“造型”误当 mesh 修型 API，或两个工具互删节点。 |
| Spring/Overslapper 与 Bend Show 二择一或分阶段 | 先在代表性链上比较造型可控性、耗时、峰值误差、Undo、重开；如果分阶段，前一工具先 bake/释放接管。 | 同时往同一 FK 写驱动而声称可自然叠加。 |

生产验收最少覆盖：不等长/带键 FK、反射或缩放父级、引用与锁通道、动画层/时间重映射、非顺序跳帧、智能/逐帧交接、保存重开、Undo/Redo、插件缺失与失败恢复。每个案例记录版本、输入、原/后快照、世界空间误差及失败残留；单位和误差阈值按镜头定义，不把内部默认值当作跨项目保证。

## 7. 本次范围与未完成项

- 本页已完成上表所列源文件的静态对比，未对全库所有工具穷举，也未对第三方 DLL 内部做完整反编译。
- 未跑同场景/同参数 A/B 性能与动画质量 benchmark，因此没有“快几倍”“替代所有随动工具”等结论。
- 本地账户模式只改变本地准入判定；原生快速路径仍有自己的 session gate。几何代码有 NumPy 回退，但不能据 UI 解锁就声称所有 DLL 功能或交接路径都已覆盖。
- Maya 直验结果由父任务的验收记录保存，不把本页的静态推断写为实际运行事实。`inventory/status/open_ui` 是本次可维护入口边界，后续要增加 install/bake/handoff 的公开 API，应先补参数契约、dry-run、失败回滚和对应 Maya 实测。
