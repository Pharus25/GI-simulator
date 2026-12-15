"""无垠蔚蓝之歌：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:balladoftheboundlessblue'
KEY = 'balladoftheboundlessblue'
IDENTITY = 14426
PASSIVE_NAME = '蔚蓝深空'

# 上游 r1～r5 values：r1 为 8%（每层普通攻击增伤，百分点）、6%（每层重击增伤，百分点）。
PARAMETER_SEMANTICS = ('normal_damage_per_stack', 'charged_damage_per_stack')

MAX_STACKS = 3
BUFF_SECONDS = 6
BUFF_FRAMES = BUFF_SECONDS * 60
ICD_SECONDS = 0.3
ICD_FRAMES = round(ICD_SECONDS * 60)
BUFF_KEY = 'balladoftheboundlessblue.buff'
ICD_KEY = 'balladoftheboundlessblue.icd'
# 与 gcsim 的差异：gcsim 对装备者在场时的任何命中（含战技、爆发）都会进内置冷却并 +1 层，
# 只是不刷新增益；本地描述为「普通攻击或重击命中敌人后」，按本地实现仅处理普攻与重击命中。
TRIGGER_DAMAGE_TYPES = ('normal', 'charged')


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'max_stacks': MAX_STACKS,
        'duration': BUFF_SECONDS,
        'cooldown': ICD_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.stacks',
        'name': PASSIVE_NAME,
        'phase': 'on_hit / collect',
        'snapshot': 'live',
        'condition': '装备者在前台以普通攻击或重击命中敌人（每 0.3 秒至多触发一次）',
        'effect': '获得 1 层增益（至多 3 层），持续 6 秒并刷新持续时间；每层提升普通攻击伤害 8%～16%、重击伤害 6%～12%（命中时实时读取）',
        'implementation': 'gi_simulator.equipment.weapons.ballad_of_the_boundless_blue.mechanics:on_weapon_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '效果结束',
        'phase': 'expiry',
        'condition': '6 秒持续时间结束或 0.3 秒内置冷却结束（到期帧仍生效，下一帧失效）',
        'effect': '清除增伤层数或恢复触发冷却',
        'implementation': 'gi_simulator.equipment.weapons.ballad_of_the_boundless_blue.mechanics:expire_ballad_of_the_boundless_blue',
    },
)
