"""长夜之誓：身份、件数规则与机制索引。"""
SOURCE = 'artifact:longnightsoath'
KEY = 'longnightsoath'
IDENTITY = 15039

EFFECT_2PC = "下落攻击造成的伤害提升25%。"
EFFECT_4PC = ("装备者的下落攻击/重击/元素战技命中敌人后，获得1/2/2层「永照的流辉」，由下落攻击、重击或元素战技产生的该效果分别"
              "每1秒至多触发一次。永照的流辉：下落攻击造成的伤害提升15%，持续6秒，至多叠加5层，每层持续时间独立计算。")

PLUNGE_BONUS = 25
STACK_BONUS = 15
MAX_STACKS = 5
STACK_DURATION = 6
INTERVAL = 1
STACKS_BY_TYPE = {'plunge': 1, 'charged': 2, 'skill': 2}
EFFECT_NAME = '永照的流辉'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'damage_bonus': PLUNGE_BONUS}, 'damage_types': ['plunge']},),
    'manual': ({'pieces': 4, 'stats': {'damage_bonus': STACK_BONUS * MAX_STACKS}, 'damage_types': ['plunge'],
                'condition': '装备者在场时自己的下落攻击 / 重击 / 元素战技命中敌人获得 1 / 2 / 2 层「永照的流辉」（三种来源各自'
                             ' 1 秒一次）：每层下落攻击伤害 +15%，每层独立持续 6 秒，至多 5 层（满层时替换最早的一层）。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.longnightsoath'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '下落攻击伤害 +25%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.stacks', 'name': '永照的流辉叠层', 'phase': 'hit',
     'condition': '至少装备4件，装备者在场时自己的下落攻击 / 重击 / 元素战技命中敌人，该来源 1 秒间隔就绪',
     'effect': '获得 1 / 2 / 2 层，每层独立 6 秒；已满 5 层时替换最早获得的一层（gcsim MultipleRefreshNoRemove）',
     'implementation': f'{_IMPL}.mechanics:gain_stacks'},
    {'id': f'{SOURCE}.bonus', 'name': '下落攻击增伤', 'phase': 'collect', 'condition': '至少装备4件，层数大于 0',
     'effect': '每层下落攻击伤害 +15%', 'implementation': f'{_IMPL}.mechanics:collect_buffs'},
)
