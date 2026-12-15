"""苍纹角杯：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:ashgravendrinkinghorn'
KEY = 'ashgravendrinkinghorn'
IDENTITY = 14427
PASSIVE_NAME = '图帕克之握'

# 上游 r1～r5 values（百分点）：r1 为生命值上限的 40%。
PARAMETER_SEMANTICS = ('hp_damage_ratio',)

COOLDOWN_SECONDS = 15
COOLDOWN_FRAMES = COOLDOWN_SECONDS * 60
PROC_DELAY_FRAMES = 1
ICD_KEY = 'ashgravendrinkinghorn.icd'
PROC_EVENT_KEY = 'ashgravendrinkinghorn.proc'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'cooldown': COOLDOWN_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.proc',
        'name': PASSIVE_NAME,
        'phase': 'on_hit / reaction / battle',
        'condition': '装备者在前台攻击命中敌人（不限伤害类型，含对敌人造成伤害的反应；每 15 秒至多触发一次）',
        'effect': '触发当帧锁面板，1 帧后对目标造成基于装备者生命值上限 40%/50%/60%/70%/80% 的物理范围伤害（无元素附着）',
        'implementation': 'gi_simulator.equipment.weapons.ash_graven_drinking_horn.mechanics:trigger_proc',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '冷却结束',
        'phase': 'expiry',
        'condition': '15 秒（900 帧）冷却结束（到期帧仍处于冷却，下一帧就绪）',
        'effect': '恢复触发冷却',
        'implementation': 'gi_simulator.equipment.weapons.ash_graven_drinking_horn.mechanics:expire_ash_graven_drinking_horn',
    },
)
