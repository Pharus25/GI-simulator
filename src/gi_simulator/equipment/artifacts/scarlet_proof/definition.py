"""血红之证：身份、件数规则与机制索引。"""
SOURCE = 'artifact:scarletproof'
KEY = 'scarletproof'
IDENTITY = 15047

EFFECT_2PC = "攻击力提高18%。"
EFFECT_4PC = "装备者触发星扩散反应后的10秒内，暴击率提升16%，星扩散反应伤害提升40%。"

ATTACK_PERCENT = 18
CRIT_RATE = 16
STELLAR_SWIRL_BONUS = 40
WINDOW_DURATION = 10
WINDOW_KEY = 'scarletproof.window'

ARTIFACT_RULES = {
    'automatic': (
        {'pieces': 2, 'stats': {'attack_percent': ATTACK_PERCENT}, 'damage_types': []},
    ),
    'manual': (
        {
            'pieces': 4,
            'stats': {'crit_rate': CRIT_RATE},
            'damage_types': [],
            'condition': '装备者触发星扩散后十秒内（EquipmentState 记录窗口，按帧战斗自动到期）；星扩散反应伤害提升 40% 以反应修正作用于装备者。',
        },
    ),
}

MECHANISMS = (
    {'id': 'artifact:scarletproof.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect',
     'condition': '至少装备2件', 'effect': '攻击力提高18%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': 'artifact:scarletproof.window', 'name': '4件套星扩散后', 'phase': 'event',
     'condition': '至少装备4件，装备者触发星扩散（前后台均可）', 'effect': '十秒内暴击率提升16%，装备者的星扩散反应伤害提升40%',
     'implementation': 'gi_simulator.equipment.artifacts.scarlet_proof.mechanics:open_window'},
    {'id': 'artifact:scarletproof.expiry', 'name': '窗口结束', 'phase': 'expiry',
     'condition': '十秒结束', 'effect': '清除暴击率与星扩散增伤',
     'implementation': 'gi_simulator.equipment.artifacts.scarlet_proof.mechanics:expire_scarlet_proof'},
)
