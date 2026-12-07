"""追忆之注连：身份、件数规则与机制索引。"""
SOURCE = 'artifact:shimenawasreminiscence'
KEY = 'shimenawasreminiscence'
IDENTITY = 15019

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = ("施放元素战技时，如果角色的元素能量高于或等于15点，则会流失15点元素能量，使接下来的10秒内，普通攻击、重击、"
              "下落攻击造成的伤害提高50%，持续期间内该效果不会再次触发。")

ATTACK_BONUS = 18
ENERGY_COST = 15
DAMAGE_BONUS = 50
DAMAGE_TYPES = ('normal', 'charged', 'plunge')
WINDOW_DURATION = 10
WINDOW_KEY = 'shimenawasreminiscence.window'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'attack_percent': ATTACK_BONUS}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'damage_bonus': DAMAGE_BONUS}, 'damage_types': list(DAMAGE_TYPES),
                'condition': '装备者在场施放元素战技且当前元素能量不低于 15 点：流失 15 点能量，10 秒内普通攻击、重击、'
                             '下落攻击伤害 +50%，期间不再触发；需要当前元素能量（按帧战斗自动提供）。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.shimenawasreminiscence'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '攻击力 +18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.window', 'name': '流失能量开启增伤', 'phase': 'cast',
     'condition': '至少装备4件，装备者在场施放元素战技，元素能量 ≥ 15，且不在 10 秒窗口内',
     'effect': '流失 15 点元素能量（按帧战斗在施放时扣除，gcsim 为 10 帧后），开启 10 秒窗口',
     'implementation': f'{_IMPL}.mechanics:open_window'},
    {'id': f'{SOURCE}.damage_bonus', 'name': '普攻 / 重击 / 下落增伤', 'phase': 'collect', 'condition': '窗口持续期间',
     'effect': '普通攻击、重击、下落攻击伤害 +50%', 'implementation': f'{_IMPL}.mechanics:collect_buffs'},
)
