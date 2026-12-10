"""溢彩心念：身份、参数语义与机制索引。"""
SOURCE = 'weapon:vividnotions'
KEY = 'vividnotions'
IDENTITY = 14519

PLUNGE_NAME = '初霞之彩'
SKILL_BURST_NAME = '苍暮之辉'
BUFF_DURATION = 15
CLEAR_DELAY = 0.1

PLUNGE_KEY = f'{KEY}.dawns_first_hue'
SKILL_BURST_KEY = f'{KEY}.twilights_splendor'
CLEAR_KEY = f'{KEY}.clear_after_hit'

# 上游 r1～r5 values：攻击力提升、初霞之彩下落暴伤、苍暮之辉下落暴伤
PARAMETER_SEMANTICS = ('atk_percent', 'plunge_crit_damage', 'skill_burst_crit_damage')


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.vivid_notions.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.atk',
        'name': '落虹之愿·攻击力',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '按精炼提升装备者攻击力百分比',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.plunge_cd',
        'name': f'{PLUNGE_NAME} / {SKILL_BURST_NAME}',
        'phase': 'collect',
        'snapshot': 'live',
        'condition': '对应状态激活期间，作用于装备者的下落攻击（命中时实时读取）',
        'effect': '按精炼提升下落攻击暴击伤害',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.cast',
        'name': '落虹之愿·施放触发',
        'phase': 'on_cast',
        'condition': '进行下落攻击时开启「初霞之彩」；施放元素战技或元素爆发时开启「苍暮之辉」',
        'effect': '各自持续 15 秒',
        'implementation': f'{_MODULE}:trigger_on_cast',
    },
    {
        'id': f'{SOURCE}.hit',
        'name': '落虹之愿·坠地冲击解除',
        'phase': 'on_hit',
        'condition': '装备者下落攻击坠地冲击命中敌人（非下坠期间碰撞）',
        'effect': '命中 0.1 秒后解除未被刷新的「初霞之彩」与「苍暮之辉」',
        'implementation': f'{_MODULE}:schedule_clear_on_hit',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '落虹之愿·到期',
        'phase': 'expiry',
        'condition': '15 秒持续时间结束或命中 0.1 秒后解除',
        'effect': '移除对应状态',
        'implementation': f'{_MODULE}:expire_vivid_notions',
    },
)
