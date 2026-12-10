"""尘光七谕：身份、参数语义与机制索引。"""
SOURCE = 'weapon:angelosheptades'
KEY = 'angelosheptades'
IDENTITY = 14523

LIGHT_NAME = '先导之光'
SATIETY_NAME = '指引者的餍足'
LIGHT_DURATION = 20
ENERGY_ICD = 14
REFRESH_INTERVAL = 0.5
OFF_FIELD_HEXEREI_RATIO = 0.5

LIGHT_KEY = f'{KEY}.pathfinders_light'
ENERGY_ICD_KEY = f'{KEY}.energy_icd'

# 上游 r1～r5 values：攻击力提升、每千点攻击力增伤、增伤上限、恢复能量
PARAMETER_SEMANTICS = (
    'atk_percent',
    'damage_bonus_per_1000_atk',
    'max_damage_bonus',
    'energy_restore',
)


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


_MODULE = 'gi_simulator.equipment.weapons.angelos_heptades.mechanics'
MECHANISMS = (
    {
        'id': f'{SOURCE}.atk',
        'name': '末临者的华冠·攻击力',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '按精炼提升装备者攻击力百分比',
        'implementation': f'{_MODULE}:collect_passive_buffs',
    },
    {
        'id': f'{SOURCE}.light',
        'name': LIGHT_NAME,
        'phase': 'collect',
        'snapshot': 'live',
        'condition': '先导之光持续期间，作用于当前场上角色；魔导·秘仪下后台魔导角色获得 50%（命中时实时读取）',
        'effect': '按装备者攻击力每 1000 点提供全伤害加成（有精炼上限，战斗中每 0.5 秒刷新）',
        'implementation': f'{_MODULE}:party_light_buffs',
    },
    {
        'id': f'{SOURCE}.shield',
        'name': f'{LIGHT_NAME} / {SATIETY_NAME}',
        'phase': 'event',
        'condition': '装备者创造护盾（护盾事件，后台亦可）；回能每 14 秒至多一次',
        'effect': '开启或刷新 20 秒先导之光；冷却就绪时为装备者恢复元素能量',
        'implementation': f'{_MODULE}:on_shield_created',
    },
    {
        'id': f'{SOURCE}.expiry',
        'name': '末临者的华冠·到期与冷却',
        'phase': 'expiry',
        'condition': '20 秒先导之光结束或 14 秒回能冷却结束',
        'effect': '移除先导之光或恢复回能触发资格',
        'implementation': f'{_MODULE}:expire_angelos_heptades',
    },
)
