"""竭泽：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:endoftheline'
KEY = 'endoftheline'
IDENTITY = 15418

PASSIVE_NAME = '网破'
EFFECT_NAME = '沿洄'
PARAMETER_SEMANTICS = ('damage_from_attack',)

EFFECT_SECONDS = 15
EFFECT_FRAMES = EFFECT_SECONDS * 60
EFFECT_ICD_SECONDS = 12
EFFECT_ICD_FRAMES = EFFECT_ICD_SECONDS * 60
DMG_ICD_SECONDS = 2
DMG_ICD_FRAMES = DMG_ICD_SECONDS * 60
MAX_PROCS = 3
PROC_DELAY_FRAMES = 1

EFFECT_WINDOW_KEY = 'endoftheline.effect'
EFFECT_ICD_KEY = 'endoftheline.effect_icd'
DMG_ICD_KEY = 'endoftheline.dmg_icd'
PROC_EVENT_KEY = 'endoftheline.proc'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': EFFECT_SECONDS,
        'max_procs': MAX_PROCS,
        'proc_icd': DMG_ICD_SECONDS,
        'cooldown': EFFECT_ICD_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.cast',
        'name': f'{PASSIVE_NAME}·{EFFECT_NAME}',
        'phase': 'on_cast',
        'condition': '装备者在前台施放元素战技，且不在 12 秒（720 帧）触发冷却中',
        'effect': '获得「沿洄」15 秒（900 帧），进入 12 秒冷却，清除伤害间隔并重置触发次数',
        'implementation': 'gi_simulator.equipment.weapons.end_of_the_line.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.proc',
        'name': f'{PASSIVE_NAME}·范围伤害',
        'phase': 'on_hit / on_reaction_damage',
        'condition': '「沿洄」生效中，装备者在前台攻击命中敌人（含反应伤害），且不在 2 秒（120 帧）伤害间隔中',
        'effect': '锁定触发帧面板，1 帧后造成 80%/100%/120%/140%/160% 攻击力的物理范围伤害（无附着）；累计 3 次后移除「沿洄」，否则进入 2 秒伤害间隔',
        'implementation': 'gi_simulator.equipment.weapons.end_of_the_line.mechanics:trigger_flowrider',
    },
)
