"""漩流颂歌：身份、参数语义与机制索引。"""
SOURCE = 'weapon:hymnofthemaelstrom'
KEY = 'hymnofthemaelstrom'
IDENTITY = 14524

# 上游 r1～r5 values 的顺序（百分点）：r1 为 4% / 4% / 0.4% / 8%。
PARAMETER_SEMANTICS = ('healing_bonus', 'hp_percent', 'attack_per_1000_hp', 'attack_cap')

VINTAGE_NAME = '告真的蜜酿'
HP_THRESHOLD = 40000
HP_STEP = 1000
VINTAGE_DURATION = 10
MAX_STACKS = 3
BOOST_DURATION = 5
BOOST_MULTIPLIER = 1.75          # 冻结或星扩散后：生命值上限与攻击力提升的效果额外提高 75%
BOOST_REACTIONS = ('freeze', 'stellar_swirl')
# 描述未说明各层是否独立计时，也未说明治疗触发的间隔：按刷新共用的 10 秒持续时间、无触发间隔处理。

STACKS_KEY = 'hymn.stacks'
BOOST_KEY = 'hymn.boost'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {'id': 'weapon:hymnofthemaelstrom.healing_bonus', 'name': '治疗加成提升', 'phase': 'collect',
     'condition': '装备即生效', 'effect': '装备者治疗加成按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.hymn_of_the_maelstrom.mechanics:collect_passive_buffs'},
    {'id': 'weapon:hymnofthemaelstrom.vintage', 'name': VINTAGE_NAME, 'phase': 'healing',
     'condition': '装备者进行治疗（前后台均可）', 'effect': '获得一层，持续十秒（刷新），至多三层',
     'implementation': 'gi_simulator.equipment.weapons.hymn_of_the_maelstrom.mechanics:gain_vintage'},
    {'id': 'weapon:hymnofthemaelstrom.hp', 'name': f'{VINTAGE_NAME}·生命值上限', 'phase': 'collect',
     'condition': '拥有告真的蜜酿', 'effect': '每层装备者生命值上限按精炼提升',
     'implementation': 'gi_simulator.equipment.weapons.hymn_of_the_maelstrom.mechanics:collect_passive_buffs'},
    {'id': 'weapon:hymnofthemaelstrom.attack', 'name': f'{VINTAGE_NAME}·攻击力', 'phase': 'party_buffs',
     'condition': '拥有告真的蜜酿', 'effect': '装备者生命值上限超过 40000 的部分每 1000 点使当前场上角色攻击力提升，每层有上限',
     'implementation': 'gi_simulator.equipment.weapons.hymn_of_the_maelstrom.mechanics:party_attack_buffs'},
    {'id': 'weapon:hymnofthemaelstrom.boost', 'name': '冻结或星扩散强化', 'phase': 'event',
     'condition': '队伍中角色触发冻结或星扩散', 'effect': '五秒内生命值上限与攻击力提升额外提高 75%',
     'implementation': 'gi_simulator.equipment.weapons.hymn_of_the_maelstrom.mechanics:boost'},
    {'id': 'weapon:hymnofthemaelstrom.expiry', 'name': '效果结束', 'phase': 'expiry',
     'condition': '告真的蜜酿十秒或强化五秒结束', 'effect': '清除层数或强化',
     'implementation': 'gi_simulator.equipment.weapons.hymn_of_the_maelstrom.mechanics:expire_hymn'},
)
