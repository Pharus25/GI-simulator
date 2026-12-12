"""五郎（gorou）的战斗机制。"""
from .actions import (
    aimed_shot,
    burst_initial,
    cast_burst,
    cast_crystal_collapse,
    cast_skill,
    cast_skill_hold,
    charged_attack,
    crystal_collapse,
    high_plunge,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    normal_attack_4,
    plunge_collision,
    skill,
)
from .definition import CHARACTER_ID, DEFINITION, MECHANISMS
from .models import GorouState

__all__ = [
    'CHARACTER_ID',
    'DEFINITION',
    'GorouState',
    'MECHANISMS',
    'aimed_shot',
    'burst_initial',
    'cast_burst',
    'cast_crystal_collapse',
    'cast_skill',
    'cast_skill_hold',
    'charged_attack',
    'crystal_collapse',
    'high_plunge',
    'low_plunge',
    'normal_attack_1',
    'normal_attack_2',
    'normal_attack_3',
    'normal_attack_4',
    'plunge_collision',
    'skill',
]
