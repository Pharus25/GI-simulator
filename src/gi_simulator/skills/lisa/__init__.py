"""丽莎角色技能包；导入时不读取资源。"""
from .actions import cast_burst, cast_skill, cast_skill_hold
from .definition import CHARACTER_ID, DEFINITION, MECHANISMS

__all__ = ["CHARACTER_ID", "DEFINITION", "MECHANISMS", "cast_burst", "cast_skill", "cast_skill_hold"]
