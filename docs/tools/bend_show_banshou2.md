# Bend Show 扳手（本地版）

- tool_id：`bend_show_banshou2`，领域：`animation`，适配器：`local.1`。
- 来源：Bend Show 扳手发行包，作者联系标识 `smz15304159269`。原包没有发现授予本项目再分发权的许可证；不将第三方代码视作项目自研或开源。
- 入库：先建立 `tools_staging_pool/01_animation/bend_show_banshou2/`，完成当前 Maya 直验，再注册轻量启动器。外部载荷完整保存在 `tools_closed_source_pool/01_animation/bend_show_banshou2/vendor/`，被 `.gitignore` 忽略，未提交、未推送。
- 此目录有 2902 个载荷文件、171258597 字节。`catalog.json` 记录逐文件原版/本地 SHA256；唯一内容差异是账户脚本 `Login.active`、`restore`，不生成或导入发行方授权。原账户、原安装清单与签名保存在 `provenance/`；原安装器不能拿来校验/重装本地修改包。

## 使用

工具盒 `maya_toolkit.show_ui()` → 动画与动作 → **Bend Show 扳手（本地版）** → 打开界面。

```python
import maya_toolkit
maya_toolkit.execute_tool('bend_show_banshou2', {'action': 'open_ui'}, dry_run=True)
result = maya_toolkit.execute_tool('bend_show_banshou2', {'action': 'open_ui'})
print(result.to_dict())
```

`action` 仅支持 `inventory`（本地清单，无 Maya 依赖）、`status`（GUI Maya 只读检查）、`open_ui`（打开原面板），默认 `status`；未知参数会拒绝。面板内根到梢放入 FK 控制器并指定尾端，再选择 C 形安装或还原关键帧造型。角色镜头先另存副本。

## 预检、输出和副作用

`dry_run` 检查 Windows、Maya API>=2022、GUI 模式、326 个运行时文件 SHA，以及已加载的同名账户/插件来源；不装插件、不打开面板、不写偏好、不改选择/节点。标准输出 `data` 包含 payload、runtime_package、reused_existing_session、version、checked_files、mode；打开后追加 panel、active。

原插件已有相同内容加载时复用该会话（每个运行时文件都比 SHA），不强卸已注册节点。当前 GUI 会话复用了先前 Documents/maya 中内容相同的副本；独立 mayapy 已验证直接从项目载荷启动和安装。来源冲突拒绝打开，保存后重启 Maya，不使用危险热卸载。

`open_ui` 可能加载 Maya 节点插件，修改 Python 搜索路径、dock 和 `banshou2Launcher` 偏好；这些不受 Maya Undo 保护。本适配器**不运行原拖拽安装器、不自动覆盖用户启动插件文件**。新的场景使用自定义节点；长期保存/重开前须确认场景插件可被 Maya 找到，迁移工程或删旧安装前在副本验证。未把保存重开/交接标记为通过。

操作面板的安装/打键等修改场景；原交接会写文件并可能启动 mayapy/新 Maya。这些文件和进程副作用不是 Undo 能恢复的。引入工具盒不代表所有原 UI 功能均自动拥有公共 API 或统一 dry-run。

## 实测范围与边界

证据：`tools_staging_pool/01_animation/bend_show_banshou2/maya_verification.json` 和 `fresh_mayapy_verification.json`。

- 当前 Maya 2025：标准 API 预检、打开面板、全部页启用、临时三节 FK 安装、bend_fb 参数引起位置变化、打键、回卷有限性/段长检查通过；一个 Undo 后 UUID 节点集合恢复，选择/时间/场景 dirty 标志恢复。
- 干净 mayapy 2025：直接加载项目载荷，账户本地模式、三节 FK 安装和弯曲响应通过。进程启动另有用户环境 MSLiveLink 缺 `pymel` 的警告；不属于本工具异常，未替用户改变该插件。
- 离线测试：4 项，涵盖 Schema/拒绝未知参数、2902 文件 SHA、原清单完整性、仅账户差异及导入无 Maya 副作用。
- 尚未验收：复杂/引用 Rig、动画层、非线性时间、实时随动全部参数、智能/逐帧交接、保存重开、不同 Maya/Qt 版本及性能 A/B。DLL 保留原 session gate；回卷可以走现有 NumPy 回退，不声称所有 native 路径解锁。

## 回滚与组合

执行 `tools_closed_source_pool/01_animation/bend_show_banshou2/restore_original.py`，恢复项目内原账户并更新清单，然后重启 Maya。此时原授权限制恢复，适配器打开会检测不到本地可用状态；不删除用户场景、原下载包或 Documents 下已有安装。此前 Documents 安装的修改由此前单独保存的回滚脚本处理。

完整拆解、与 WaveIt / Overlap / Spring / SAT / OverRig / Euler / FBX 的区别和候选配方见 [对比报告](bend_show_comparison.md)。先交接回原 FK 再考虑 winding 扫描/FBX；不同时把两个工具接到同一通道。没有将这些候选组合标记为实测通过。
