"""苍翠猎弓：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:theviridescenthunt'
KEY = 'theviridescenthunt'
IDENTITY = 15409

PASSIVE_NAME = '苍翠之风'
# 上游 r1～r5 values：r1 为 40%（每跳风之眼物理伤害倍率，百分点）、14（冷却秒数）。
PARAMETER_SEMANTICS = ('damage_from_attack', 'cooldown')
PROC_CHANCE = 0.5
CYCLONE_TICKS = 9
CYCLONE_INTERVAL_FRAMES = 30
CYCLONE_DELAY_FRAMES = 1
ICD_KEY = 'theviridescenthunt.icd'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'probability': PROC_CHANCE,
        'ticks': CYCLONE_TICKS,
        'interval_frames': CYCLONE_INTERVAL_FRAMES,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.cyclone',
        'name': PASSIVE_NAME,
        'phase': 'battle',
        'condition': '装备者在前台，普通攻击或重击命中，不在冷却中，且 50% 概率判定成功（失败不进入冷却）',
        'effect': '从触发帧起第 1 帧开始每 30 帧造成 1 次、共 9 次 40%/50%/60%/70%/80% 攻击力的物理伤害（武器伤害，锁触发帧面板，切人不取消），并进入 14/13/12/11/10 秒冷却',
        'implementation': 'gi_simulator.equipment.weapons.the_viridescent_hunt.battle:resolved',
    },
)
