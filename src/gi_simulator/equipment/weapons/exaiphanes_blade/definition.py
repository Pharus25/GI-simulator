"""星锋剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:exaiphanesblade'
KEY = 'exaiphanesblade'
IDENTITY = 11521
PASSIVE_NAME = '旅者之路'

# 上游各精炼的 values 格式不同：r1 为 16% / 8 / 3 / 5（攻击力、持续秒数、能量、冷却秒数，描述没有暴伤一句），
# r2～r5 为攻击力与能量两项（r5：40% / 5）。统一解析为（攻击力百分点, 能量）。
PARAMETER_SEMANTICS = ('attack_percent', 'energy')

# 只对旅行者（空、荧）生效；按角色 ID 判断，元素不限。
TRAVELER_IDS = frozenset({10000005, 10000007})
# 「每与一种元素共鸣过，暴击伤害提升 6%」：精炼 2 起才有（r1 描述没有这一句，gcsim 同）。共鸣过的元素数是账号进度，
# 战斗输入无法表达，按 gcsim 的默认值取 7 种。
RESONANCE_CRIT_DAMAGE = 6
RESONANCE_FROM_REFINEMENT = 2
RESONATED_ELEMENTS = 7
BUFF_DURATION = 8
COOLDOWN = 5
# gcsim：旅行者自己的攻击命中敌人（OnEnemyHit，前后台均可）且不在 5 秒冷却中时，获得 8 秒攻击力并回能。
WINDOW_KEY = 'exaiphanes.window'
COOLDOWN_KEY = 'exaiphanes.cooldown'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:exaiphanesblade.crit_damage', 'name': f'{PASSIVE_NAME}·元素共鸣', 'phase': 'buffs',
     'condition': '旅行者装备，精炼 2 起', 'effect': '暴击伤害提升 6% × 共鸣过的元素数（按 gcsim 默认 7 种）',
     'implementation': 'gi_simulator.equipment.weapons.exaiphanes_blade.mechanics:collect_passive_buffs'},
    {'id': 'weapon:exaiphanesblade.hit', 'name': PASSIVE_NAME, 'phase': 'hit',
     'condition': '旅行者装备，自己的攻击命中敌人（前后台均可），不在 5 秒冷却中',
     'effect': '八秒内攻击力按精炼提升，并恢复元素能量',
     'implementation': 'gi_simulator.equipment.weapons.exaiphanes_blade.mechanics:on_traveler_hit'},
    {'id': 'weapon:exaiphanesblade.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '八秒或五秒冷却结束', 'effect': '攻击力提升结束或可再次触发',
     'implementation': 'gi_simulator.equipment.weapons.exaiphanes_blade.mechanics:expire_exaiphanes'},
)
