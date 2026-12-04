"""锁面板：冻结施法者的进攻属性输入，供锁面板技能（例如申鹤元素爆发的持续伤害）的后续命中使用。

记录的内容是该角色当时的全部施法者侧增益（自身持有的效果与队伍、装备提供的增益）、装备状态和前后台。
使用时，这些增益中针对敌人的字段（减抗、减防）被去掉，改用实时的同类字段；敌人身上的效果也按实时读取。
命中级条件增益（``hit_buffs`` 与元素共鸣·粉碎之冰、坚定之岩的护盾增伤）不在这里，仍在命中时按当时状态判断。
"""
from gi_simulator.models.actions import SnapshotBuff, StatSnapshot
from gi_simulator.models.trace import BuffOrigin
from gi_simulator.equipment.models import EquipmentState
from .action_log import buff_owner, buff_source, copy_buff_source, emit_trace, mark_snapshot_buff, register_buff_source
from .effects import active_buffs

TARGET_FIELDS = {'resistance_shred': 0, 'elemental_resistance_shred': {}, 'defense_shred': 0}


def _live_buffs(request, index):
    from gi_simulator.skills import collect_character_buffs
    return [*active_buffs(request.party[index].buffs), *collect_character_buffs(request, index)]


def capture_stat_snapshot(request, index, *, dynamic_mechanisms=()) -> StatSnapshot:
    """冻结第 ``index`` 名队员此刻的进攻属性输入；``dynamic_mechanisms`` 中的机制不冻结，命中时实时读取。"""
    from gi_simulator.catalog.mechanisms import live_mechanism_ids
    member = request.party[index]
    owner = member.character.id
    dynamic = sorted({*dynamic_mechanisms, *live_mechanism_ids()})
    entries = []
    for buff in _live_buffs(request, index):
        source, mechanism = buff_source(buff)
        if mechanism in dynamic:
            continue
        entries.append(SnapshotBuff(buff=buff.model_copy(deep=True),
                                    origin=BuffOrigin(source=source, mechanism_id=mechanism, owner_id=buff_owner(buff))))
    state = request.equipment_states.get(owner)
    snapshot = StatSnapshot(source_id=owner, buffs=entries,
                            equipment_state=state.model_copy(deep=True) if state is not None else EquipmentState(),
                            off_field=index != request.active_index, dynamic_mechanisms=dynamic)
    emit_trace('stat_snapshot', str(owner), status='info', buffs=[entry.buff.name for entry in entries],
               off_field=snapshot.off_field)
    return snapshot


def _target_only(buff):
    values = {name: getattr(buff, name) for name in TARGET_FIELDS}
    if not any(values.values()):
        return None
    return copy_buff_source(buff, type(buff).model_construct(name=buff.name, **values))


def _target_totals(buffs):
    totals = {'resistance_shred': 0, 'defense_shred': 0}
    for buff in buffs:
        totals['resistance_shred'] += buff.resistance_shred
        totals['defense_shred'] += buff.defense_shred
        for element, value in buff.elemental_resistance_shred.items():
            totals[element] = totals.get(element, 0) + value
    return {key: value for key, value in totals.items() if value}


def refresh_target_fields(request, index, buffs):
    """``buffs`` 是第 ``index`` 名队员先前取得的实时施法者侧输入：保留其中的进攻字段，减抗、减防字段改按此刻实时读取。

    用于命中触发的反应事件之后（gcsim 的攻击快照先于 ``React``，反应事件加的减抗减防在 ``calc`` 时才读取）。
    减抗减防未变时原样返回。"""
    live = [buff for buff in map(_target_only, _live_buffs(request, index)) if buff is not None]
    if _target_totals(live) == _target_totals(buffs):
        return buffs
    kept = []
    for buff in buffs:
        if _target_only(buff) is not None:
            buff = copy_buff_source(buff, buff.model_copy(update={**TARGET_FIELDS, 'elemental_resistance_shred': {}},
                                                          deep=True))
        kept.append(buff)
    return [*kept, *live]


def member_inputs(request, index):
    """施法者侧属性输入：``(buffs, equipment_state, off_field, snapshotted)``。

    ``request.stat_snapshot`` 属于这名队员时使用冻结的进攻增益和装备状态，叠加实时的减抗、减防字段；
    否则全部按实时状态。
    """
    member = request.party[index]
    owner = member.character.id
    snapshot = getattr(request, 'stat_snapshot', None)
    live = _live_buffs(request, index)
    if snapshot is None or snapshot.source_id != owner:
        return live, request.equipment_states.get(owner), index != request.active_index, False
    frozen = []
    for entry in snapshot.buffs:
        buff = entry.buff.model_copy(update={**TARGET_FIELDS, 'elemental_resistance_shred': {}}, deep=True)
        register_buff_source(buff, entry.origin.source, entry.origin.mechanism_id, owner_id=entry.origin.owner_id)
        frozen.append(mark_snapshot_buff(buff))
    dynamic = set(snapshot.dynamic_mechanisms)
    kept = [buff for buff in live if buff_source(buff)[1] in dynamic]
    shred = [buff for buff in map(_target_only, live) if buff is not None and buff_source(buff)[1] not in dynamic]
    return [*frozen, *kept, *shred], snapshot.equipment_state.model_copy(deep=True), snapshot.off_field, True


def attach_periodic_snapshots(request, periodic_effects):
    """为声明 ``snapshot=True`` 且尚未记录的持续效果冻结其来源角色的属性。"""
    ids = [member.character.id for member in request.party]
    for effect in periodic_effects:
        if effect.snapshot and effect.stat_snapshot is None and effect.source_id in ids:
            effect.stat_snapshot = capture_stat_snapshot(request, ids.index(effect.source_id),
                                                         dynamic_mechanisms=effect.dynamic_mechanisms)
