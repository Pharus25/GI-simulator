"""钟剑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:thebell'
KEY = 'thebell'
IDENTITY = 12402
PASSIVE_NAME = '叛逆的守护者'

# 上游 r1～r5 values：r1 为 20%（护盾生命值倍率）/ 45（限频秒数）/ 12%（护盾庇护增伤）。
PARAMETER_SEMANTICS = ('shield_hp_percent', 'cooldown_seconds', 'shielded_damage_bonus')
SHIELD_DURATION = 10
SHIELD_KEY = 'weapon:thebell'
ICD_KEY = 'thebell.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:thebell.shield',
        'name': PASSIVE_NAME,
        'phase': 'on_health_events',
        'condition': '装备者本人受到伤害并实际扣血，45 秒一次（按本地文本只认装备者自己，gcsim 未判断受伤角色）',
        'effect': '生成仅保护装备者的无属性护盾（吸收量为装备者生命值上限的 20%/23%/26%/29%/32%，持续 10 秒或直到护盾失效）',
        'implementation': 'gi_simulator.equipment.weapons.the_bell.mechanics:trigger_shield',
    },
    {
        'id': 'weapon:thebell.damage_bonus',
        'name': f'{PASSIVE_NAME}·护盾庇护',
        'phase': 'party_buffs',
        'condition': '装备者处于护盾庇护下（装备者在场且有任意护盾，或装备者持有钟剑自身的护盾时后台也算）',
        'effect': '造成的伤害提升 12%/15%/18%/21%/24%（StatMod，随面板快照）',
        'implementation': 'gi_simulator.equipment.weapons.the_bell.mechanics:party_shielded_buffs',
    },
    {
        'id': 'weapon:thebell.expiry',
        'name': '护盾与限频结束',
        'phase': 'on_event / expiry',
        'condition': '钟剑护盾到期或被击破（ShieldEndEvent），或 45 秒限频结束',
        'effect': '清除护盾标记或恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.the_bell.mechanics:handle_shield_end',
    },
)
