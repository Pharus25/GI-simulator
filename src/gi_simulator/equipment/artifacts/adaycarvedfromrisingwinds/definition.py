"""风起之日：身份、件数规则与机制索引。"""
SOURCE = 'artifact:adaycarvedfromrisingwinds'
KEY = 'adaycarvedfromrisingwinds'
IDENTITY = 15044

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = ("普通攻击、重击、元素战技或元素爆发命中敌人后，将获得持续6秒的「风与牧歌的眷怜」：攻击力提高25%。若装备者已经完成了"
              "「魔女的课业」，则「风与牧歌的眷怜」将会升级为「风与牧歌的决意」，额外使通过考验的装备者的暴击率提升20%。装备者处于队伍"
              "后台时，也能触发上述效果。")

ATTACK_BONUS = 18
BLESSING_ATTACK = 25
RESOLVE_CRIT_RATE = 20
DURATION = 6
TRIGGER_TYPES = ('normal', 'charged', 'skill', 'burst')
BLESSING_NAME = '风与牧歌的眷怜'
RESOLVE_NAME = '风与牧歌的决意'
WINDOW_KEY = 'adaycarvedfromrisingwinds.window'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'attack_percent': ATTACK_BONUS}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'attack_percent': BLESSING_ATTACK, 'crit_rate': RESOLVE_CRIT_RATE},
                'damage_types': [],
                'condition': '装备者的普通攻击、重击、元素战技或元素爆发命中敌人后 6 秒（后台也能触发，再次命中刷新）：攻击力 +25%；'
                             '装备者为魔女会成员（catalog.affiliations）时暴击率再 +20%。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.adaycarvedfromrisingwinds'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '攻击力 +18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.window', 'name': '命中触发', 'phase': 'hit',
     'condition': '至少装备4件，装备者的普通攻击、重击、元素战技或元素爆发命中敌人（不要求在场）',
     'effect': '开启或刷新 6 秒效果（命中后生效，gcsim 同）', 'implementation': f'{_IMPL}.mechanics:open_window'},
    {'id': f'{SOURCE}.bonus', 'name': '风与牧歌的眷怜 / 决意', 'phase': 'collect', 'condition': '效果持续期间',
     'effect': '攻击力 +25%；魔女会成员暴击率再 +20%', 'implementation': f'{_IMPL}.mechanics:collect_buffs'},
)
