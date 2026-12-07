"""沙上楼阁史话：身份、件数规则与机制索引。"""
SOURCE = 'artifact:desertpavilionchronicle'
KEY = 'desertpavilionchronicle'
IDENTITY = 15027

EFFECT_2PC = "获得15%风元素伤害加成。"
EFFECT_4PC = "重击命中敌人后，该角色的普通攻击速度提升10%，普通攻击、重击与下落攻击造成的伤害提升40%，持续15秒。"

ANEMO_BONUS = 15
ATTACK_SPEED = 10
DAMAGE_BONUS = 40
DAMAGE_TYPES = ('normal', 'charged', 'plunge')
DURATION = 15
WINDOW_KEY = 'desertpavilionchronicle.window'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'elemental_damage_bonus': {'anemo': ANEMO_BONUS}}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'damage_bonus': DAMAGE_BONUS}, 'damage_types': list(DAMAGE_TYPES),
                'condition': '装备者的重击命中敌人后 15 秒（再次命中刷新）：普通攻击、重击、下落攻击伤害 +40%，普通攻击速度 +10%'
                             '（攻速只在按帧战斗中生效）。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.desertpavilionchronicle'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '风元素伤害加成 +15%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.window', 'name': '重击命中', 'phase': 'hit', 'condition': '至少装备4件，装备者的重击命中敌人',
     'effect': '开启或刷新 15 秒效果（命中后生效，gcsim 同）', 'implementation': f'{_IMPL}.mechanics:open_window'},
    {'id': f'{SOURCE}.damage_bonus', 'name': '普攻 / 重击 / 下落增伤', 'phase': 'collect', 'condition': '效果持续期间',
     'effect': '普通攻击、重击、下落攻击伤害 +40%', 'implementation': f'{_IMPL}.mechanics:collect_buffs'},
    {'id': f'{SOURCE}.attack_speed', 'name': '普通攻击速度', 'phase': 'battle', 'condition': '效果持续期间',
     'effect': '普通攻击速度 +10%（按帧战斗中只作用于接在普通攻击之后的普通攻击，同 gcsim 按普攻状态判定）',
     'implementation': f'{_IMPL}.battle:attack_speed'},
)
