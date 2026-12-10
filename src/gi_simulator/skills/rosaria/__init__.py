"""罗莎莉亚角色技能包。"""
from .actions import cast_burst, cast_lance_tick, cast_skill
from .definition import CHARACTER_ID, DEFINITION, MECHANISMS

__all__ = ['CHARACTER_ID', 'DEFINITION', 'MECHANISMS', 'cast_burst', 'cast_lance_tick', 'cast_skill']
