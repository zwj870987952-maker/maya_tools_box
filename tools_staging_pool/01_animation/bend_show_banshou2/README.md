# BendShow 准入记录

2026-12-11：先建立待整理条目，保留完整载荷于闭源池；当前 Maya 2025 完成三节 FK 安装/弯曲/打键、回卷和 Undo 直验后，注册标准启动器 `bend_show_banshou2`。本条目保留候选入口及测试证据，业务算法未重构。

- `launch_candidate.py`：可拖入 Maya 的轻量候选入口。
- `maya_admission.json`：第一次安装与撤销检查。
- `maya_verification.json`：正式 API / UI / FK 造型 / 打键 / 数值检查。
- `fresh_mayapy_verification.json`：项目载荷独立进程检查。
- 说明：`docs/tools/bend_show_banshou2.md`。
- 拆解对比：`docs/tools/bend_show_comparison.md`。

只对列出的范围转正为 UI 启动桥接，不把全部第三方业务接口声称为经过验证的正式 API。载荷仅本机保存，不随普通 Git 提交。
