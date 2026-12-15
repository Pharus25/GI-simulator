"""暗巷的酒与诗：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:wineandsong'
KEY = 'wineandsong'
IDENTITY = 14410

PASSIVE_NAME = '变化万端'
# 上游 r1～r5 values：r1 为 14%（冲刺体力消耗降低，百分点）、20%（攻击力提升，百分点）。
# 普攻命中后减少冲刺体力消耗的部分，因本项目 battle/runtime.py 不模拟体力而未实现。
PARAMETER_SEMANTICS = ('sprint_stamina_reduction', 'attack_percent')
BUFF_SECONDS = 5
BUFF_FRAMES = BUFF_SECONDS * 60
BUFF_KEY = 'wineandsong.attack'


def passive_summary(ranks):
    return {
        **dict(zip(PARAMETER_SEMANTICS, ranks)),
        'duration': BUFF_SECONDS,
    }


MECHANISMS = (
    {
        'id': f'{SOURCE}.attack',
        'name': f'{PASSIVE_NAME}·攻击力提升',
        'phase': 'on_cast / collect',
        'condition': '装备者在前台使用冲刺或替代冲刺（不含普攻命中降低冲刺体力消耗，引擎不模拟体力）',
        'effect': '5 秒内攻击力提升 20%/25%/30%/35%/40%，再次触发刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.wine_and_song.mechanics:on_sprint_cast',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '增益到期',
        'phase': 'expiry',
        'condition': '5 秒（300 帧）持续时间结束（到期帧仍生效，下一帧失效）',
        'effect': '清除攻击力加成',
        'implementation': 'gi_simulator.equipment.weapons.wine_and_song.mechanics:expire_in_place',
    },
)
