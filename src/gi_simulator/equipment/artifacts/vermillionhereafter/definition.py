"""辰砂往生录：身份、件数规则与机制索引。"""
SOURCE = 'artifact:vermillionhereafter'
KEY = 'vermillionhereafter'
IDENTITY = 15023

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = ("施放元素爆发后，将产生持续16秒的「潜光」效果：攻击力提升8%；并在角色的生命值降低时，攻击力进一步提升10%，至多通过这种"
              "方式提升4次，每0.8秒至多触发一次。「潜光」效果将在角色退场时消失；持续期间再次施放元素爆发，将移除原有的「潜光」。")

ATTACK_BONUS = 18
BASE_ATTACK = 8
STACK_ATTACK = 10
MAX_STACKS = 4
DURATION = 16
INTERVAL = 0.8
EFFECT_NAME = '潜光'

WINDOW_KEY = 'vermillionhereafter.window'
ICD_KEY = 'vermillionhereafter.icd'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'attack_percent': ATTACK_BONUS}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'attack_percent': BASE_ATTACK + STACK_ATTACK * MAX_STACKS}, 'damage_types': [],
                'condition': '装备者在场施放元素爆发后 16 秒「潜光」：攻击力 +8%；装备者生命值降低时每次再 +10%（至多 4 次，0.8 秒'
                             '一次）；退场时消失，再次施放元素爆发时重新开始。生命值降低来自生命变化事件（受到伤害或消耗生命值）。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.vermillionhereafter'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '攻击力 +18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.window', 'name': '潜光', 'phase': 'cast', 'condition': '至少装备4件，装备者在场施放元素爆发',
     'effect': '开启（或重新开启）16 秒潜光，层数清零', 'implementation': f'{_IMPL}.mechanics:open_window'},
    {'id': f'{SOURCE}.stacks', 'name': '生命值降低叠层', 'phase': 'health',
     'condition': '潜光期间装备者生命值降低，0.8 秒一次（gcsim 不区分是谁的生命值降低）',
     'effect': '攻击力再 +10%，至多 4 次', 'implementation': f'{_IMPL}.mechanics:gain_stack'},
    {'id': f'{SOURCE}.bonus', 'name': '潜光攻击力', 'phase': 'collect', 'condition': '潜光期间',
     'effect': '攻击力 +8% + 10%×层数', 'implementation': f'{_IMPL}.mechanics:collect_buffs'},
    {'id': f'{SOURCE}.switch', 'name': '退场移除', 'phase': 'switch', 'condition': '装备者退场',
     'effect': '潜光与层数立即消失', 'implementation': f'{_IMPL}.mechanics:leave_field'},
)
