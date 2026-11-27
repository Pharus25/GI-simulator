"""裁断：身份、参数语义与机制索引。"""
SOURCE = 'weapon:verdict'
KEY = 'verdict'
IDENTITY = 12512

# 上游 r1～r5 values 的顺序：r1 为 20%（攻击力，百分点）/ 18%（每枚约印的元素战技增伤，百分点）。
PARAMETER_SEMANTICS = ('attack_percent', 'skill_bonus_per_seal')

SEAL_NAME = '约印'
SEAL_DURATION = 15
SEAL_MAX = 2
CLEAR_DELAY = 0.2       # 元素战技造成伤害 0.2 秒后移除所有约印
LUNAR_INTERVAL = 1      # 每 1 秒至多通过月结晶获取一枚


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_IMPL = 'gi_simulator.equipment.weapons.verdict.mechanics'
MECHANISMS = (
    {'id': 'weapon:verdict.attack', 'name': '攻击力提升', 'phase': 'collect', 'condition': '常驻',
     'effect': '按精炼提高装备者攻击力', 'implementation': f'{_IMPL}:collect_passive_buffs'},
    {'id': 'weapon:verdict.seal', 'name': SEAL_NAME, 'phase': 'event',
     'condition': '队伍角色拾取结晶晶片（结晶护盾事件），或队伍触发月结晶（每 1 秒至多一次）',
     'effect': '获得一枚约印（至多 2 枚）；所有约印的 15 秒持续时间一起刷新', 'implementation': f'{_IMPL}:gain_seal'},
    {'id': 'weapon:verdict.skill_bonus', 'name': f'{SEAL_NAME}·元素战技增伤', 'phase': 'hit_buffs',
     'condition': '持有约印，装备者的元素战技伤害命中', 'effect': '每枚约印按精炼提升本次伤害（命中时读取，gcsim 同）',
     'snapshot': 'live', 'implementation': f'{_IMPL}:seal_bonus'},
    {'id': 'weapon:verdict.clear', 'name': f'{SEAL_NAME}移除', 'phase': 'on_hit / expiry',
     'condition': '持有约印时装备者的元素战技首次造成伤害（此后 0.2 秒内的元素战技伤害仍享受增伤），或约印持续时间结束',
     'effect': '0.2 秒后移除所有约印', 'implementation': f'{_IMPL}:open_clear_window'},
)
