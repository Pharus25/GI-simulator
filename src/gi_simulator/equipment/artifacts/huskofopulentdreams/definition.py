"""华馆梦醒形骸记：身份、件数规则与机制索引。"""
SOURCE = 'artifact:huskofopulentdreams'
KEY = 'huskofopulentdreams'
IDENTITY = 15021

EFFECT_2PC = "防御力提高30%。"
EFFECT_4PC = ("装备此圣遗物套装的角色在以下情况下，将获得「问答」效果：在场上用岩元素攻击命中敌人后获得一层，每0.3秒至多触发一次；"
              "在队伍后台中，每3秒获得一层。问答至多叠加4层，每层能提供6%防御力与6%岩元素伤害加成。每6秒，若未获得问答效果，"
              "将损失一层。")

DEFENSE_BONUS = 30
STACK_DEFENSE = 6
STACK_GEO = 6
MAX_STACKS = 4
INTERVAL = 0.3
OFF_FIELD_INTERVAL = 3
DECAY_INTERVAL = 6

ICD_KEY = 'huskofopulentdreams.icd'
DECAY_KEY = 'huskofopulentdreams.decay'

ARTIFACT_RULES = {
    'automatic': ({'pieces': 2, 'stats': {'defense_percent': DEFENSE_BONUS}, 'damage_types': []},),
    'manual': ({'pieces': 4, 'stats': {'defense_percent': STACK_DEFENSE * MAX_STACKS,
                                       'elemental_damage_bonus': {'geo': STACK_GEO * MAX_STACKS}}, 'damage_types': [],
                'condition': '「问答」每层防御力 +6%、岩元素伤害 +6%（至多 4 层）：装备者在场时自己的岩元素攻击命中敌人获得一层'
                             '（0.3 秒一次）；在后台每 3 秒获得一层；6 秒未获得则损失一层。初始层数可由装备状态 stacks 指定；'
                             '后台叠层与损失只在按帧战斗中自动推进。'},),
}

_IMPL = 'gi_simulator.equipment.artifacts.huskofopulentdreams'
MECHANISMS = (
    {'id': f'{SOURCE}.static_2pc', 'name': '2件套常驻属性', 'phase': 'collect', 'condition': '至少装备2件',
     'effect': '防御力 +30%', 'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs'},
    {'id': f'{SOURCE}.bonus', 'name': '问答层数', 'phase': 'collect', 'condition': '至少装备4件，层数大于 0',
     'effect': '每层防御力 +6%、岩元素伤害加成 +6%', 'implementation': f'{_IMPL}.mechanics:collect_buffs'},
    {'id': f'{SOURCE}.on_field_stack', 'name': '在场岩元素命中叠层', 'phase': 'hit',
     'condition': '至少装备4件，装备者在场时自己的岩元素攻击命中敌人，0.3 秒一次',
     'effect': '获得一层（满层时仍算作获得，重置 6 秒损失计时）', 'implementation': f'{_IMPL}.mechanics:gain_on_field'},
    {'id': f'{SOURCE}.off_field_stack', 'name': '后台叠层', 'phase': 'battle',
     'condition': '至少装备4件，装备者退场后（或开场就在后台）每 3 秒仍在后台',
     'effect': '获得一层；再次登场后停止，下次退场重新计时（gcsim 同）', 'implementation': f'{_IMPL}.battle:battle_adapter'},
    {'id': f'{SOURCE}.decay', 'name': '层数损失', 'phase': 'expiry', 'condition': '上次获得问答后 6 秒内未再获得',
     'effect': '损失一层，之后每 6 秒再损失一层，直到再次获得或层数归零', 'implementation': f'{_IMPL}.mechanics:expire_in_place'},
)
