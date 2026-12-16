"""弹弓：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:slingshot'
KEY = 'slingshot'
IDENTITY = 15304
PASSIVE_NAME = '弹弓'

# 上游 r1～r5 values（百分点）：36%/42%/48%/54%/60%（0.3 秒内击中增伤）。
PARAMETER_SEMANTICS = ('damage_bonus',)

FAST_TRAVEL_LIMIT_FRAMES = 18  # gcsim: travel > 18 才算超时
TIMEOUT_PENALTY = -10.0  # 本地描述固定值：超过 0.3 秒伤害下降 10%，不随精炼变化


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'timeout_penalty': TIMEOUT_PENALTY,
        'fast_travel_limit_frames': FAST_TRAVEL_LIMIT_FRAMES,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.bonus',
        'name': PASSIVE_NAME,
        'phase': 'hit_buffs',
        'snapshot': 'live',
        'condition': '装备者的普通攻击与重击命中（不含达达利亚近战形态普攻/重击、恰斯卡带夜魂标签的普攻/重击）',
        'effect': '命中帧与发射（锁面板）帧之差 ≤ 18 帧时伤害提高 36%/42%/48%/54%/60%；＞ 18 帧时伤害下降 10%',
        'implementation': 'gi_simulator.equipment.weapons.slingshot.mechanics:hit_damage_bonus',
    },
)
