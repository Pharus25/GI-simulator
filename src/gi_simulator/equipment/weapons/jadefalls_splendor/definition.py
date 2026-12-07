"""碧落之珑：身份、参数语义与机制索引。"""
SOURCE = 'weapon:jadefallssplendor'
KEY = 'jadefallssplendor'
IDENTITY = 14505
PASSIVE_NAME = '定土玉圭'
WINDOW_DURATION = 3
ENERGY_INTERVAL_SECONDS = 2.5
# gcsim jadefallssplendor.go 使用 142 帧（约 2.37 秒）以对齐白术每 2.5 秒刷新护盾时的 6 次回能；
# 注释保留本地描述 2.5 秒并按 gcsim 142 帧调度。
ENERGY_DELAY_FRAMES = 142
WINDOW_KEY = f'{KEY}.window'

# 上游 r1～r5 values（点数与百分点）：回能、每 1000 生命值元素伤害加成、元素伤害加成上限（r1 为 4.5 / 0.3% / 12%）。
PARAMETER_SEMANTICS = ('energy_restored', 'elemental_damage_per_1000_hp', 'max_elemental_damage')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MECHANICS = 'gi_simulator.equipment.weapons.jadefalls_splendor.mechanics'
_BATTLE = 'gi_simulator.equipment.weapons.jadefalls_splendor.battle'
MECHANISMS = (
    {
        'id': f'{SOURCE}.burst',
        'name': f'{PASSIVE_NAME}·爆发触发',
        'phase': 'cast',
        'condition': '装备者施放元素爆发',
        'effect': '产生或刷新持续 3 秒的「定土玉圭」效果',
        'implementation': f'{_MECHANICS}:activate_on_burst',
    },
    {
        'id': f'{SOURCE}.shield',
        'name': f'{PASSIVE_NAME}·护盾触发',
        'phase': 'event',
        'condition': '装备者创造护盾（前台或后台均可）',
        'effect': '产生或刷新持续 3 秒的「定土玉圭」效果',
        'implementation': f'{_MECHANICS}:activate_on_shield',
    },
    {
        'id': f'{SOURCE}.elemental_damage',
        'name': f'{PASSIVE_NAME}·元素伤害加成',
        'phase': 'buffs',
        'condition': '「定土玉圭」效果期间',
        'effect': '基于装备者生命值上限，每 1000 点使对应元素类型伤害加成提高 0.3%～1.1%，至多 12%～44%',
        'implementation': f'{_MECHANICS}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.energy',
        'name': f'{PASSIVE_NAME}·能量恢复',
        'phase': 'battle',
        'condition': '「定土玉圭」持续期间（按 gcsim 为激活/刷新后 142 帧，未再次刷新覆盖）',
        'effect': '为装备者恢复按精炼提升的元素能量（4.5～6.5 点）',
        'implementation': f'{_BATTLE}:state_event',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '定土玉圭结束',
        'phase': 'expiry',
        'condition': '3 秒持续时间结束',
        'effect': '清除「定土玉圭」状态',
        'implementation': f'{_MECHANICS}:expire_jadefalls_splendor',
    },
)
