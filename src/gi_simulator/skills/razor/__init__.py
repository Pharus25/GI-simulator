"""雷泽角色技能包。"""
from .actions import cast_burst, cast_skill, cast_skill_hold
from .definition import CHARACTER_ID, DEFINITION, MECHANISMS

__all__ = ['CHARACTER_ID', 'DEFINITION', 'MECHANISMS', 'cast_burst', 'cast_skill', 'cast_skill_hold']
