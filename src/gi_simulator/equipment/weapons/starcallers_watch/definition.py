"""祭星者之望：身份、参数语义与机制索引。"""
SOURCE = 'weapon:starcallerswatch'
KEY = 'starcallerswatch'
IDENTITY = 14517

# 上游 r1～r5 values 的顺序：r1 为 100（元素精通点数）/ 28%（伤害提升百分点）。
PARAMETER_SEMANTICS = ('elemental_mastery', 'mirror_damage_bonus')

MIRROR_NAME = '照夜之镜'
MIRROR_DURATION = 15
MIRROR_INTERVAL = 14


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


MECHANISMS = (
    {
        'id': 'weapon:starcallerswatch.mastery',
        'name': '元素精通',
        'phase': 'collect',
        'condition': '装备即生效',
        'effect': '按精炼提高装备者元素精通',
        'implementation': 'gi_simulator.equipment.weapons.starcallers_watch.mechanics:collect_passive_buffs',
    },
    {
        'id': 'weapon:starcallerswatch.mirror',
        'name': '照夜之镜',
        'phase': 'event',
        'condition': '装备者创造护盾（护盾事件）且十四秒限频就绪',
        'effect': '获得十五秒照夜之镜，并开始十四秒限频',
        'implementation': 'gi_simulator.equipment.weapons.starcallers_watch.mechanics:activate_mirror',
    },
    {
        'id': 'weapon:starcallerswatch.mirror_bonus',
        # gcsim 在伤害时结算（攻击修正），锁面板不冻结。
        'snapshot': 'live',
        'name': '照夜之镜增伤',
        'phase': 'collect',
        'condition': '照夜之镜存在，对象为队伍中的当前场上角色',
        'effect': '造成的伤害按精炼提升',
        'implementation': 'gi_simulator.equipment.weapons.starcallers_watch.mechanics:party_mirror_buffs',
    },
    {
        'id': 'weapon:starcallerswatch.expiry',
        'name': '照夜之镜结束与限频恢复',
        'phase': 'expiry',
        'condition': '照夜之镜或限频时间结束',
        'effect': '移除效果或恢复可触发状态',
        'implementation': 'gi_simulator.equipment.weapons.starcallers_watch.mechanics:expire_starcaller',
    },
)
