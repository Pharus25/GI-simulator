"""冷寂迸音：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:sequenceofsolitude'
KEY = 'sequenceofsolitude'
IDENTITY = 15432
PASSIVE_NAME = '静发'

# 上游 r1～r5 values：基于生命值上限的 40%～80% 物理范围伤害（百分点）。
PARAMETER_SEMANTICS = ('hp_damage_ratio',)
COOLDOWN_SECONDS = 15
COOLDOWN_FRAMES = COOLDOWN_SECONDS * 60
PROC_DELAY_FRAMES = 1
ICD_KEY = 'sequenceofsolitude.icd'
PROC_EVENT_KEY = 'sequenceofsolitude.proc'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'cooldown': COOLDOWN_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.proc',
        'name': PASSIVE_NAME,
        'phase': 'on_hit / on_reaction_damage / battle',
        'condition': '装备者在场，其攻击命中敌人（含装备者触发的反应伤害，不含超绽放、烈绽放），且 15 秒冷却未生效',
        'effect': '进入 15 秒冷却，并于 1 帧后在目标位置造成基于触发时生命值上限 40%/50%/60%/70%/80% 的物理范围伤害（武器伤害，无元素附着）',
        'implementation': 'gi_simulator.equipment.weapons.sequence_of_solitude.mechanics:trigger_proc',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': f'{PASSIVE_NAME}冷却结束',
        'phase': 'expiry',
        'condition': '15 秒冷却时间结束',
        'effect': '恢复「静发」的触发资格',
        'implementation': 'gi_simulator.equipment.weapons.sequence_of_solitude.mechanics:expire_in_place',
    },
)
