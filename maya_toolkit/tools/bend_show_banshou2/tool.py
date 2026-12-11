"""Framework entry: only inventory/status/open_ui, not unverified business APIs."""
from maya_toolkit.framework.base_tool import BaseMayaTool
from maya_toolkit.framework.models import ToolResult


class BendShowTool(BaseMayaTool):
    tool_id = 'bend_show_banshou2'
    tool_name = 'Bend Show 扳手（本地版）'
    category = 'animation'
    version = 'local.1'
    description = 'FK链C/S轮廓、回卷、实时随动及烘焙交接的原生面板。本地修改副本；仅Windows Maya2025.2直验，交接/复杂Rig未全验。'
    parameters_schema = {'type': 'object', 'properties': {'action': {'type': 'string', 'enum': ['inventory', 'status', 'open_ui'], 'default': 'status'}}, 'additionalProperties': False}

    def validate(self, action='status', **kwargs):
        if kwargs or action not in ('inventory', 'status', 'open_ui'):
            return ToolResult.fail(message='Unknown action/arguments', errors=['INVALID_ARGUMENTS'])
        try:
            from . import runtime
            data = runtime.inventory() if action == 'inventory' else runtime.preflight()
            return ToolResult.ok(message='Read-only BendShow preflight', data=data, dry_run=True)
        except Exception as exc:
            return ToolResult.fail(message=str(exc), errors=[str(exc)])

    def execute(self, action='status', **kwargs):
        checked = self.validate(action=action, **kwargs)
        if not checked.success:
            return checked
        from . import runtime
        data = runtime.open_ui() if action == 'open_ui' else checked.data
        return ToolResult.ok(message='BendShow local bridge ready', data=data,
                             warnings=['本地修改不等于发行方授权；仅本机保存，未发布。', 'open_ui加载插件、修改Python路径和启动器偏好；这些不由Maya Undo撤销。'] if action == 'open_ui' else [])

    def show_ui(self, parent=None):
        result = self.run(action='open_ui')
        if not result.success:
            raise RuntimeError(result.message)
        return result.data
