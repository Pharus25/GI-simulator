"""以理服人：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:debateclub'
KEY = 'debateclub'
IDENTITY = 12305
PASSIVE_NAME = '有话直说'

# 上游 r1～r5 values：60%～120% 攻击力伤害倍率（百分点）。
# 15 秒持续与 3 秒冷却写在描述文本中，不在 values 里，由 validation.py 模板校验。
# gcsim AddStatus(..., true) 含卡肉延长，本项目不模拟卡肉。
PARAMETER_SEMANTICS = ('damage_from_attack',)

DURATION = 15
COOLDOWN = 3
DURATION_FRAMES = DURATION * 60
COOLDOWN_FRAMES = COOLDOWN * 60
DAMAGE_DELAY_FRAMES = 1

EFFECT_KEY = 'debateclub.effect'
ICD_KEY = 'debateclub.icd'
PROC_KEY = 'debateclub.proc'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.activate',
        'name': PASSIVE_NAME,
        'phase': 'on_cast',
        'condition': '装备者在场施放元素战技（动作开始时）',
        'effect': '清除 3 秒伤害冷却，获得持续 15 秒的效果',
        'implementation': 'gi_simulator.equipment.weapons.debate_club.mechanics:activate_on_skill',
    },
    {
        'id': f'{SOURCE}.proc',
        'name': f'{PASSIVE_NAME}·伤害',
        'phase': 'hit',
        'condition': '效果期间，装备者在场以普通攻击或重击命中敌人，且不在 3 秒冷却中',
        'effect': '进入 3 秒冷却，触发当帧锁面板，1 帧后在小范围内造成 60%/75%/90%/105%/120% 攻击力的物理伤害',
        'implementation': 'gi_simulator.equipment.weapons.debate_club.mechanics:trigger_proc',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果或冷却结束',
        'phase': 'expiry',
        'condition': '15 秒效果或 3 秒冷却到期',
        'effect': '移除效果或恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.debate_club.mechanics:expire_debate_club',
    },
)
