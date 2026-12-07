"""真语秘匣：身份、参数语义与机制索引。"""
SOURCE = 'weapon:reliquaryoftruth'
KEY = 'reliquaryoftruth'
IDENTITY = 14521

SECRET_NAME = '伪言之秘'
MOON_NAME = '真识之月'
SECRET_DURATION = 12
MOON_DURATION = 4
BOTH_MULTIPLIER = 1.5

SECRET_KEY = f'{KEY}.secret_of_lies'
MOON_KEY = f'{KEY}.moon_of_truth'

# 上游 r1～r5 values：暴击率、伪言之秘元素精通、真识之月暴击伤害
PARAMETER_SEMANTICS = ('crit_rate', 'secret_elemental_mastery', 'moon_crit_damage')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.reliquary_of_truth.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.crit_rate',
        'name': '伪言的真意·暴击率',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '按精炼提升装备者暴击率',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.secret',
        'name': SECRET_NAME,
        'phase': 'collect',
        'snapshot': 'live',
        'condition': '装备者自身在场施放元素战技后 12 秒内（与真识之月共存时提升至 1.5 倍）',
        'effect': '按精炼提升装备者元素精通',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.moon',
        'name': MOON_NAME,
        'phase': 'collect',
        'snapshot': 'live',
        'condition': '装备者造成直接月绽放反应伤害后 4 秒内（与伪言之秘共存时提升至 1.5 倍）',
        'effect': '按精炼提升装备者暴击伤害',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.triggers',
        'name': '伪言的真意·触发',
        'phase': 'on_cast / on_reaction_damage',
        'condition': '装备者在场施放战技触发伪言之秘；装备者造成直接月绽放伤害触发真识之月',
        'effect': '开启或刷新对应状态持续时间',
        'implementation': f'{_MODULE}:ReliquaryOfTruth',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '伪言的真意·到期',
        'phase': 'expiry',
        'condition': '伪言之秘 12 秒或真识之月 4 秒结束',
        'effect': '移除对应状态',
        'implementation': f'{_MODULE}:expire_reliquary_of_truth',
    },
)
