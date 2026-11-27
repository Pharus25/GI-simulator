"""未竟的遐思：身份、件数规则与机制索引。"""
SOURCE = 'artifact:unfinishedreverie'
KEY = 'unfinishedreverie'
IDENTITY = 15036

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = "脱离战斗状态3秒后，造成的伤害提升50%。在战斗状态下，附近不存在处于燃烧状态下的敌人超过6秒后，上述伤害提升效果每秒降低10%，直到降低至0%；存在处于燃烧状态下的敌人时，每秒提升10%，直到达到50%。装备此圣遗物套装的角色处于队伍后台时，依然会触发该效果。"

ATTACK_PERCENT = 18
STACK_BONUS = 10          # 每层（每秒变化量）10%
MAX_STACKS = 5
CHECK_INTERVAL = 30       # gcsim：每 0.5 秒检查附近（8 米）是否有燃烧状态的敌人
STEP_INTERVAL = 60        # 每次变化后 1 秒内不再变化
NO_BURNING_FRAMES = 6 * 60

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'attack_percent': ATTACK_PERCENT}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {}, 'damage_types': [],
                'condition': '造成的伤害提升 50%（开场即脱离战斗状态 3 秒后的满层）；附近超过 6 秒没有燃烧状态的敌人时每秒'
                             '降低 10%，存在时每秒提升 10%，后台同样生效。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.unfinishedreverie'
MECHANISMS = (
    {'id': 'artifact:unfinishedreverie.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '攻击力提高 18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:unfinishedreverie.bonus', 'name': '增伤', 'phase': 'collect', 'condition': '至少装备4件',
     'effect': '造成的伤害提升 10% × 层数（初始 5 层，按面板计算时读取，gcsim StatMod 同）',
     'implementation': f'{_IMPL}.mechanics:collect_passive_buffs'},
    {'id': 'artifact:unfinishedreverie.stacks', 'name': '燃烧检查', 'phase': 'battle',
     'condition': '每 30 帧检查：敌人处于燃烧状态则记录；超过 360 帧未见燃烧则减 1 层，本次检查看到燃烧则加 1 层；'
                  '每次变化后 60 帧内不再变化（gcsim 同）',
     'effect': '层数在 0～5 之间变化', 'implementation': f'{_IMPL}.battle:battle_adapter'},
)
