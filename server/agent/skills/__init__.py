from agent.schemas.common import NodeType
from agent.skills.cinema import CinemaSkill
from agent.skills.history_choice import HistoryChoiceSkill
from agent.skills.lesson_script import LessonScriptSkill
from agent.skills.sandbox import SandboxSkill
from agent.skills.script_kill import ScriptKillSkill

SKILL_BY_TYPE = {
    NodeType.HISTORY_CHOICE: HistoryChoiceSkill(),
    NodeType.SCRIPT_KILL: ScriptKillSkill(),
    NodeType.CINEMA: CinemaSkill(),
    NodeType.SANDBOX: SandboxSkill(),
    NodeType.LESSON_SCRIPT: LessonScriptSkill(),
}

__all__ = [
    "SKILL_BY_TYPE",
    "CinemaSkill",
    "HistoryChoiceSkill",
    "LessonScriptSkill",
    "SandboxSkill",
    "ScriptKillSkill",
]
