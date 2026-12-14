from agent.schemas.cinema import CinemaConfig
from agent.schemas.common import CourseIntent, CourseOutline, NodeType
from agent.schemas.history_choice import HistoryChoiceConfig
from agent.schemas.lesson_script import LessonScriptConfig
from agent.schemas.sandbox import SandboxConfig
from agent.schemas.script_kill import ScriptKillConfig

SCHEMA_BY_TYPE = {
    NodeType.HISTORY_CHOICE: HistoryChoiceConfig,
    NodeType.SCRIPT_KILL: ScriptKillConfig,
    NodeType.CINEMA: CinemaConfig,
    NodeType.SANDBOX: SandboxConfig,
    NodeType.LESSON_SCRIPT: LessonScriptConfig,
}

__all__ = [
    "CinemaConfig",
    "CourseIntent",
    "CourseOutline",
    "HistoryChoiceConfig",
    "LessonScriptConfig",
    "NodeType",
    "SCHEMA_BY_TYPE",
    "SandboxConfig",
    "ScriptKillConfig",
]
