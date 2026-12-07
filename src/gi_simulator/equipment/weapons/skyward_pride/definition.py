"""天空之傲：身份、参数语义与机制索引。"""
SOURCE = 'weapon:skywardpride'
KEY = 'skywardpride'
IDENTITY = 12501
PASSIVE_NAME = '斩裂晴空的龙脊'
BLADE_NAME = '真空刃'

# 上游 r1～r5 values（百分点）：r1 为 8% / 80%。
PARAMETER_SEMANTICS = ('damage_bonus', 'vacuum_blade_damage')

BUFF_DURATION = 20
MAX_BLADES = 8
WINDOW_KEY = 'skywardpride.window'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:skywardpride.damage',
        'name': f'{PASSIVE_NAME}·伤害提高',
        'phase': 'buffs',
        'condition': '常驻',
        'effect': '造成的伤害按精炼提升',
        'implementation': 'gi_simulator.equipment.weapons.skyward_pride.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:skywardpride.window',
        'name': f'{PASSIVE_NAME}·施放爆发',
        'phase': 'cast',
        'condition': '装备者在场时施放元素爆发',
        'effect': f'开启持续 {BUFF_DURATION} 秒、至多 {MAX_BLADES} 次{BLADE_NAME}的窗口（重置次数）',
        'implementation': 'gi_simulator.equipment.weapons.skyward_pride.mechanics:open_window',
    },
    {
        'id': 'weapon:skywardpride.vacuum_blade',
        'name': BLADE_NAME,
        'phase': 'battle',
        'condition': f'按帧战斗中，窗口持续期间装备者的普通攻击或重击命中（至多 {MAX_BLADES} 次）',
        'effect': '一帧后额外造成攻击力按精炼比例的物理伤害（gcsim 同，无冷却）',
        'implementation': 'gi_simulator.equipment.weapons.skyward_pride.battle:resolved',
    },
    {
        'id': 'weapon:skywardpride.expiry',
        'name': f'{BLADE_NAME}窗口结束',
        'phase': 'expiry',
        'condition': f'{BUFF_DURATION} 秒结束',
        'effect': '关闭真空刃触发窗口并清零剩余次数',
        'implementation': 'gi_simulator.equipment.weapons.skyward_pride.mechanics:expire_skyward_pride',
    },
)
