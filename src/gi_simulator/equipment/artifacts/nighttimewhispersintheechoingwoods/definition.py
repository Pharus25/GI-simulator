"""回声之林夜话：身份、件数规则与机制索引。"""
SOURCE = 'artifact:nighttimewhispersintheechoingwoods'
KEY = 'nighttimewhispersintheechoingwoods'
IDENTITY = 15034

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = "施放元素战技后的10秒内，岩元素伤害加成提升20%；若处于结晶反应产生的护盾庇护下，或附近存在月结晶反应产生的月笼，上述效果提高150%，进一步提高的效果将在不满足上述条件的1秒后移除。"
ATTACK_PERCENT = 18
GEO_BONUS = 20
ENHANCE_RATIO = 150
DURATION = 10
LINGER = 1                # 不满足条件后进一步提高的效果保留 1 秒
MOONDRIFT_TICK = 2        # gcsim：每 2 秒检查一次附近的月笼

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'attack_percent': ATTACK_PERCENT}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {}, 'damage_types': [],
                'condition': '施放元素战技后 10 秒内岩元素伤害加成 +20%；处于结晶护盾庇护下或附近存在月笼时提高 150%'
                             '（条件结束后保留 1 秒）。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.nighttimewhispersintheechoingwoods'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '攻击力提高 18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.window', 'name': '施放元素战技', 'phase': 'on_cast', 'condition': '装备者在场施放元素战技',
     'effect': '开启 10 秒岩元素伤害加成窗口（刷新）', 'implementation': f'{_IMPL}.mechanics:open_window'},
    {'id': f'{SOURCE}.geo_bonus', 'name': '岩元素伤害加成', 'phase': 'collect', 'condition': '窗口内',
     'effect': '岩元素伤害加成 +20%，强化时 +50%（按面板计算时读取，gcsim StatMod 同）',
     'implementation': f'{_IMPL}.mechanics:collect_passive_buffs'},
    {'id': f'{SOURCE}.enhanced', 'name': '结晶护盾 / 月笼强化', 'phase': 'event / battle',
     'condition': '装备者在场时处于结晶护盾庇护下（拾取晶片、带着结晶护盾切入），或窗口内每 2 秒检查到附近存在月笼',
     'effect': '效果提高 150%；护盾结束、装备者退场或月笼消失后保留 1 秒（gcsim lastF 判定）',
     'implementation': f'{_IMPL}.battle:battle_adapter'},
)
