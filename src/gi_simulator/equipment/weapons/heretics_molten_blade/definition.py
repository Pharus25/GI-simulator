"""熔猎异端之刃：身份、参数语义、常量与机制索引。"""
SOURCE = 'weapon:hereticsmoltenblade'
KEY = 'hereticsmoltenblade'
IDENTITY = 11435

PARAMETER_SEMANTICS = ('min_attack_percent', 'max_attack_percent')
PASSIVE_NAME = '独光的赐坠'
BUFF_NAME = '映落瞳中的初光'
BUFF_DURATION = 14
COOLDOWN = 14
MAX_DISTANCE = 7  # 满加成所需上一秒移动距离（米），来自 gcsim，本地文本未写

WINDOW_KEY = f'{KEY}.window'
ICD_KEY = f'{KEY}.icd'


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': f'{SOURCE}.skill_atk',
        'name': PASSIVE_NAME,
        'phase': 'on_cast',
        'condition': '装备者在场施放元素战技（后续动作不触发），14 秒限频',
        'effect': (
            f'获得持续 {BUFF_DURATION} 秒的「{BUFF_NAME}」，按上一秒移动距离在最低～最高攻击力加成间线性插值'
            f'（满加成需 {MAX_DISTANCE} 米；本引擎不模拟移动距离，按帧战斗中取最低值，可通过显式接口记录距离）'
        ),
        'implementation': 'gi_simulator.equipment.weapons.heretics_molten_blade.mechanics:on_skill_cast',
    },
    {
        'id': f'{SOURCE}.switch_clear',
        'name': f'{BUFF_NAME}·退场移除',
        'phase': 'on_switch',
        'condition': '装备者退场',
        'effect': f'移除「{BUFF_NAME}」（{COOLDOWN} 秒限频继续计时，重新登场不恢复）',
        'implementation': 'gi_simulator.equipment.weapons.heretics_molten_blade.mechanics:clear_on_leave',
    },
)
