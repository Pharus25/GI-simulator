"""有乐御簾切：身份、参数语义与机制索引。"""
SOURCE = 'weapon:urakumisugiri'
KEY = 'urakumisugiri'
IDENTITY = 11514
PASSIVE_NAME = '锦之花与龛中剑'

# 上游 r1～r5 values（百分点）：r1 为 16% / 24% / 20%。
PARAMETER_SEMANTICS = ('normal_bonus', 'skill_bonus', 'defense_percent')

BOOST_DURATION = 15
BOOST_MULTIPLIER = 2  # 「进一步提升 100%」
# 本地描述为「队伍中附近的角色在场上造成岩元素伤害后」：只计当前场上角色造成的岩元素伤害。
# gcsim 对任意队员（含后台）造成的岩元素伤害都会触发，与本地描述不同。
BOOST_KEY = 'urakumisugiri.boost'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:urakumisugiri.passive', 'name': PASSIVE_NAME, 'phase': 'buffs',
     'condition': '常驻', 'effect': '普通攻击与元素战技伤害按精炼提升，处于强化期间提升 100%；装备者防御力提升',
     'implementation': 'gi_simulator.equipment.weapons.uraku_misugiri.mechanics:collect_passive_buffs'},
    {'id': 'weapon:urakumisugiri.boost', 'name': f'{PASSIVE_NAME}·强化', 'phase': 'on_party_damage',
     'condition': '当前场上角色造成岩元素伤害（gcsim 不限场上角色）',
     'effect': '十五秒内普通攻击与元素战技增伤提升 100%（刷新）',
     'implementation': 'gi_simulator.equipment.weapons.uraku_misugiri.mechanics:observe_geo_damage'},
    {'id': 'weapon:urakumisugiri.expiry', 'name': '强化结束', 'phase': 'expiry',
     'condition': '十五秒结束', 'effect': '增伤恢复为基础值',
     'implementation': 'gi_simulator.equipment.weapons.uraku_misugiri.mechanics:expire_uraku_misugiri'},
)
