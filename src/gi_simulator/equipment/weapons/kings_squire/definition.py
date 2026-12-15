"""王下近侍：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:kingssquire'
KEY = 'kingssquire'
IDENTITY = 15417

PASSIVE_NAME = '迷宫之王的教导'
EFFECT_NAME = '森林教诲'
# 上游 r1～r5 values：r1 为 "60"（元素精通）、"100%"（攻击力倍率，百分点）。
PARAMETER_SEMANTICS = ('elemental_mastery', 'damage_from_attack')

BUFF_SECONDS = 12
BUFF_FRAMES = BUFF_SECONDS * 60
ICD_SECONDS = 20
ICD_FRAMES = ICD_SECONDS * 60
PROC_DELAY_FRAMES = 1

BUFF_WINDOW_KEY = 'kingssquire.teachings'
ICD_KEY = 'kingssquire.icd'
PROC_EVENT_KEY = 'kingssquire.proc'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_SECONDS,
        'cooldown': ICD_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.teachings',
        'name': f'{PASSIVE_NAME}·{EFFECT_NAME}',
        'phase': 'on_cast / collect',
        'condition': '装备者在前台施放元素战技或元素爆发，且不在 20 秒（1200 帧）冷却中',
        'effect': '获得「森林教诲」12 秒（720 帧），元素精通提升 60/80/100/120/140 点，并进入 20 秒冷却；切换角色时提前移除',
        'implementation': 'gi_simulator.equipment.weapons.kings_squire.mechanics:on_skill_or_burst_cast',
    },
    {
        'id': f'{SOURCE}.proc',
        'name': f'{PASSIVE_NAME}·退场或结束伤害',
        'phase': 'on_transition / expiry',
        'condition': '「森林教诲」持续 12 秒到期（第 720 帧仍在生效）或装备者退场被提前移除，仅触发一次',
        'effect': '先移除增益并锁定当前面板，1 帧后对附近一名敌人造成 100%/120%/140%/160%/180% 攻击力的物理伤害（无附着）',
        'implementation': 'gi_simulator.equipment.weapons.kings_squire.mechanics:remove_on_transition',
    },
)
