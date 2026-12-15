"""且住亭御咄：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:tamayurateinoohanashi'
KEY = 'tamayurateinoohanashi'
IDENTITY = 13432

# 上游 r1～r5 values（百分点）：施放元素战技时攻击力提升。
# 10% 移动速度提升不模拟（战斗模拟器无移速加成系统）。
PARAMETER_SEMANTICS = ('attack_percent',)
PASSIVE_NAME = '好事者奔行灯'
BUFF_DURATION = 10


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_atk',
        'name': PASSIVE_NAME,
        'phase': 'on_cast',
        'condition': '装备者在场施放元素战技（后续动作不触发）',
        'effect': '攻击力提升 20%/25%/30%/35%/40%，持续 10 秒，再次施放刷新持续时间',
        'implementation': 'gi_simulator.equipment.weapons.tamayuratei_no_ohanashi.mechanics:on_skill_cast',
    },
)
