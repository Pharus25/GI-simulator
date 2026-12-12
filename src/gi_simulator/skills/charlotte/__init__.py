"""夏洛蒂（charlotte）的战斗机制。

说明：
- 本地战技描述中「未到最大画幅就松手」的长按（长按伤害 + 瞬时剪影）gcsim 没有帧数据，暂不实现；
  长按均按达到最大画幅（长按拍照伤害 + 聚焦印象）处理。
- 突破一「冲击力瞬间」（击败带有「聚焦印象」的敌人时减少战技冷却）在单目标模型中不模拟。
- 四命「以督促为责任」：gcsim 超过 20 秒内 5 次限制后不再提供 10% 伤害加成；本地描述仅限制能量恢复次数，
  伤害加成不受次数限制，按本地描述实现。
"""
from .actions import (
    burst_damage,
    c6_coordinated,
    cast_burst,
    cast_skill,
    cast_skill_hold,
    charged_attack,
    focused_impression,
    high_plunge,
    kamera_damage,
    low_plunge,
    normal_attack_1,
    normal_attack_2,
    normal_attack_3,
    plunge_collision,
    skill_hold,
    skill_press,
    snappy_silhouette,
    spiritbreath_thorn,
)
from .definition import CHARACTER_ID, DEFINITION, MECHANISMS
from .models import CharlotteInputs, CharlotteState

__all__ = [
    'CHARACTER_ID',
    'DEFINITION',
    'MECHANISMS',
    'CharlotteInputs',
    'CharlotteState',
    'normal_attack_1',
    'normal_attack_2',
    'normal_attack_3',
    'charged_attack',
    'plunge_collision',
    'low_plunge',
    'high_plunge',
    'spiritbreath_thorn',
    'skill_press',
    'skill_hold',
    'snappy_silhouette',
    'focused_impression',
    'burst_damage',
    'kamera_damage',
    'c6_coordinated',
    'cast_skill',
    'cast_skill_hold',
    'cast_burst',
]
