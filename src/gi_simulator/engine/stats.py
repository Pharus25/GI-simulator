from gi_simulator.engine.action_log import (ATOMIC_TYPES, buff_source, buff_owner, copy_buff_source, count_trace,
                                            emit_owned_trace, trace_recording)
from copy import deepcopy
from dataclasses import dataclass
from typing import Any, Dict, Iterable

from enka.enums.gi import Element, FightPropType
from enka.models.gi import Character

from gi_simulator.models import Buff
from gi_simulator.models.trace import BuffUsage, BuffOrigin


BUFF_FIELDS = (
    "attack_percent", "flat_attack", "hp_percent", "flat_hp", "defense_percent",
    "flat_defense", "elemental_mastery", "energy_recharge", "crit_rate", "crit_damage", "damage_bonus",
    "all_elemental_damage_bonus", "resistance_shred",
    "defense_shred", "defense_ignore", "reaction_bonus", "healing_bonus", "incoming_healing_bonus", "shield_strength",
)


def sum_buffs(buffs: Iterable[Buff], damage_type=None) -> Dict[str, Any]:
    """Add all generic buff modifiers by field."""
    totals: Dict[str, Any] = {"elemental_damage_bonus": {}, "elemental_resistance_shred": {}, "elemental_crit_damage": {}}
    for buff in buffs:
        if buff.damage_types and damage_type not in buff.damage_types:
            continue
        totals.setdefault('reaction_modifiers', []).extend(buff.reaction_modifiers)
        for field in BUFF_FIELDS:
            totals[field] = totals.get(field, 0.0) + getattr(buff, field)
        for field in ("elemental_damage_bonus", "elemental_resistance_shred", "elemental_crit_damage"):
            for element, value in getattr(buff, field).items():
                element_totals = totals[field]
                element_totals[element] = element_totals.get(element, 0.0) + value
    return totals


def fight_value(character: Character, prop: FightPropType, default: float = 0.0) -> float:
    """Read a numeric Enka fight property, returning a default when absent."""
    fight_prop = character.stats.get(prop)
    return float(fight_prop.value) if fight_prop is not None else default


@dataclass(frozen=True)
class ResolvedStats:
    """One independent calculation snapshot, including modifier provenance."""
    buffs: tuple[Buff, ...]
    totals: dict[str, Any]
    stats: dict[str, float]
    buff_usages: tuple[BuffUsage, ...] = ()


def used_buff_values(buff, fields, *, element=None):
    """The single field selector shared by explanations and result snapshots."""
    values = {}
    for name in fields:
        value = getattr(buff, name, 0)
        if isinstance(value, dict):
            value = value.get(element, 0)
        if value:
            values[name] = value
    return values


def _copy_buff(buff):
    """Independent copy, equal to ``buff.model_copy(deep=True)`` but cheaper: atomic field values are shared,
    flat containers of atomic values (element bonus maps, damage types) are copied, the rest is deep-copied."""
    copied = buff.__copy__()
    values = copied.__dict__
    for name, value in values.items():
        if isinstance(value, ATOMIC_TYPES):
            continue
        if type(value) is dict and all(isinstance(k, ATOMIC_TYPES) and isinstance(v, ATOMIC_TYPES)
                                       for k, v in value.items()):
            values[name] = value.copy()
        elif type(value) is list and all(isinstance(item, ATOMIC_TYPES) for item in value):
            values[name] = value.copy()
        else:
            values[name] = deepcopy(value)
    return copied


def resolve_combat_stats(character, buffs=(), *, weapon=None, artifacts=None,
                         off_field=False, equipment_state=None, damage_type=None,
                         usage_fields=None, element=None, equipment_snapshot=False,
                         live_equipment=None, non_extra=False, stats_only=False) -> ResolvedStats:
    """Collect equipment once and share the same filtered modifiers with logs.

    ``equipment_snapshot`` marks equipment modifiers as read from a stat snapshot (锁面板) in usages.
    ``live_equipment`` = ``(equipment_state, off_field)`` at hit time: with a snapshot, equipment modifiers whose
    mechanism is declared ``'snapshot': 'live'`` are collected from it instead of the frozen state.
    ``non_extra`` 只算非 Extra 属性（gcsim ``NonExtraStat``）：不含 ``extra`` 增益与属性换算结果，不记录用量。
    ``stats_only`` 只需要面板（``stats``）时使用：不复制增益、不记录用量，``buffs`` 与 ``buff_usages`` 为空。
    """
    from gi_simulator.equipment import collect_buffs
    from .effects import active_buffs
    from .action_log import is_snapshot_buff, buff_source
    given = list(active_buffs(buffs))
    equipment = collect_buffs(
        character, weapon=weapon, artifacts=artifacts, off_field=off_field,
        equipment_state=equipment_state, damage_type=damage_type)
    live = []
    if equipment_snapshot and live_equipment is not None:
        from gi_simulator.catalog.mechanisms import live_mechanism_ids
        dynamic = set(live_mechanism_ids())
        equipment = [buff for buff in equipment if buff_source(buff)[1] not in dynamic]
        live_state, live_off_field = live_equipment
        live = [buff for buff in collect_buffs(character, weapon=weapon, artifacts=artifacts, off_field=live_off_field,
                                               equipment_state=live_state, damage_type=damage_type)
                if buff_source(buff)[1] in dynamic]
    collected = [*given, *equipment, *live]
    if non_extra:
        plain = _non_extra_buffs(collected)
        totals = sum_buffs(plain, damage_type)
        return ResolvedStats(tuple(plain), totals, resolve_stats(character, totals, weapon=weapon))
    locked = {id(buff) for buff in given if is_snapshot_buff(buff)}
    if equipment_snapshot:
        locked.update(id(buff) for buff in equipment)
    collected = _materialize_conversions(character, collected, locked, weapon=weapon, damage_type=damage_type)
    if stats_only:
        _explain_collected_buffs(character, collected, damage_type=damage_type,
                                 usage_fields=usage_fields, element=element)
        # sum_buffs skips the same non-applicable buffs, in the same order, as the copies below.
        totals = sum_buffs(collected, damage_type)
        return ResolvedStats((), totals, resolve_stats(character, totals, weapon=weapon))
    used, usages = [], []
    fields = usage_fields if usage_fields is not None else (
        *BUFF_FIELDS, 'elemental_damage_bonus', 'elemental_resistance_shred', 'elemental_crit_damage')
    for buff in collected:
        if buff.damage_types and damage_type not in buff.damage_types:
            continue
        source, mechanism = buff_source(buff)
        origin = BuffOrigin(source=source, mechanism_id=mechanism, owner_id=buff_owner(buff))
        copied = _copy_buff(buff)
        # Preserve source before deep copies lose their trace-collector identity.
        for modifier in copied.reaction_modifiers:
            if not modifier.name:
                modifier.name = buff.name
            if modifier.origin is None:
                modifier.origin = origin.model_copy(deep=True)
        used.append(copied)
        values = used_buff_values(buff, fields, element=element)
        if values and source != 'artifact:stats':
            # Artifact main/substats belong to the equipped panel, not passives.
            usages.append(BuffUsage(name=buff.name, origin=origin, recipient_id=character.id,
                values=values, element=element.name.lower() if element is not None else None,
                timing='snapshot' if id(buff) in locked else 'dynamic'))
    _explain_collected_buffs(character, collected, damage_type=damage_type,
                             usage_fields=usage_fields, element=element)
    totals = sum_buffs(used, damage_type)
    return ResolvedStats(tuple(used), totals, resolve_stats(character, totals, weapon=weapon), tuple(usages))


def _non_extra_buffs(buffs, *, keep_extra=False):
    """换算来源面板用的增益：带换算的 Buff 保留自身固定属性（如护摩之杖的生命值提升），只去掉换算；
    ``keep_extra`` 为假时再去掉 ``extra`` 增益（gcsim ``NonExtraStat``）。"""
    return [b if not b.conversions else b.model_copy(update={'conversions': []})
            for b in buffs if keep_extra or not b.extra]


def _materialize_conversions(character, buffs, locked, *, weapon, damage_type):
    """把 ``StatConversion`` 换算成具体数值：来源属性取不含换算结果的面板，只计算一次。"""
    pending = [b for b in buffs if b.conversions and (not b.damage_types or damage_type in b.damage_types)]
    if not pending:
        return buffs
    # 换算成面板属性的（赤沙之杖、护摩之杖等，gcsim 为 Extra 属性、读 NonExtraStat）不含 Extra 增益；
    # 换算成伤害加成的（八重神子突破四、艾梅莉埃突破四等，gcsim 结算伤害时读 Stat）含 Extra 增益。
    # 两者都不含换算结果本身，因而不会循环。
    stats = resolve_stats(character, sum_buffs(_non_extra_buffs(buffs), damage_type), weapon=weapon)
    full = resolve_stats(character, sum_buffs(_non_extra_buffs(buffs, keep_extra=True), damage_type), weapon=weapon)
    result = []
    for buff in buffs:
        if not buff.conversions:
            result.append(buff)
            continue
        update = {'conversions': []}
        for conversion in buff.conversions:
            source = full if conversion.target == 'damage_bonus' else stats
            if conversion.target == 'elemental_damage_bonus':
                bonus = dict(update.get('elemental_damage_bonus', buff.elemental_damage_bonus))
                bonus[conversion.element] = bonus.get(conversion.element, 0) + conversion.amount(source)
                update['elemental_damage_bonus'] = bonus
            else:
                update[conversion.target] = update.get(conversion.target, getattr(buff, conversion.target)) + conversion.amount(source)
        converted = copy_buff_source(buff, buff.model_copy(update=update, deep=True))
        if id(buff) in locked:
            locked.add(id(converted))
        result.append(converted)
    return result


def _explain_collected_buffs(character, buffs, *, damage_type, usage_fields, element):
    """Describe modifiers from this snapshot without collecting or evaluating again."""
    recording = trace_recording()
    for buff in buffs:
        applicable = not buff.damage_types or damage_type in buff.damage_types
        used_fields = list(used_buff_values(buff, usage_fields or (), element=element)) if applicable else []
        if not applicable:
            kind, status, reason = 'buff_filtered', 'skipped', 'damage type does not match'
        elif used_fields:
            kind, status, reason = 'buff_used', 'triggered', 'used by calculation'
        else:
            kind, status, reason = 'buff_read', 'info', 'available in stat snapshot'
        source, mechanism_id = buff_source(buff)
        if not recording:
            count_trace(status, mechanism_id)
            continue
        emit_owned_trace(kind, source, mechanism_id=mechanism_id,
                         owner_id=buff_owner(buff), buff_name=buff.name, status=status,
                         used_fields=used_fields, reason=reason, character_id=character.id,
                         damage_type=damage_type, buff=buff.model_dump(mode='json'))


def resolve_stats(character: Character, buffs: Dict[str, Any], *, weapon=None) -> Dict[str, float]:
    """Pure panel arithmetic; passive modifiers must be supplied explicitly."""
    from gi_simulator.equipment.weapons.builds import weapon_stats
    equipment = weapon_stats(character, weapon)
    weapon_attack = equipment.get('base_attack', 0)
    weapon_crit_damage = equipment.get('crit_damage', 0)
    base_attack = fight_value(character, FightPropType.FIGHT_PROP_BASE_ATTACK) + weapon_attack
    attack_percent = fight_value(character, FightPropType.FIGHT_PROP_ATTACK_PERCENT)

    base_hp = fight_value(character, FightPropType.FIGHT_PROP_BASE_HP)
    hp_percent = fight_value(character, FightPropType.FIGHT_PROP_HP_PERCENT)

    base_defense = fight_value(character, FightPropType.FIGHT_PROP_BASE_DEFENSE)
    defense_percent = fight_value(character, FightPropType.FIGHT_PROP_DEFENSE_PERCENT)

    def baseline(final_prop, base, percent, flat_prop):
        if final_prop in character.stats:
            return fight_value(character, final_prop)
        return base * (1 + percent) + fight_value(character, flat_prop)

    return {
        "attack": baseline(FightPropType.FIGHT_PROP_CUR_ATTACK, base_attack, attack_percent,
                           FightPropType.FIGHT_PROP_ATTACK)
        + base_attack * (buffs.get("attack_percent", 0) + equipment.get('attack_percent', 0))
        + buffs.get("flat_attack", 0),
        "hp": baseline(FightPropType.FIGHT_PROP_MAX_HP, base_hp, hp_percent, FightPropType.FIGHT_PROP_HP)
        + base_hp * (buffs.get("hp_percent", 0) + equipment.get('hp_percent', 0))
        + buffs.get("flat_hp", 0),
        "defense": baseline(FightPropType.FIGHT_PROP_CUR_DEFENSE, base_defense, defense_percent,
                            FightPropType.FIGHT_PROP_DEFENSE)
        + base_defense * (buffs.get("defense_percent", 0) + equipment.get('defense_percent', 0))
        + buffs.get("flat_defense", 0),
        "elemental_mastery": fight_value(character, FightPropType.FIGHT_PROP_ELEMENT_MASTERY)
        + buffs.get("elemental_mastery", 0) + equipment.get('elemental_mastery', 0),
        "energy_recharge": fight_value(character, FightPropType.FIGHT_PROP_CHARGE_EFFICIENCY, 1.0)
        + buffs.get("energy_recharge", 0) + equipment.get('energy_recharge', 0),
        "shield_strength": buffs.get('shield_strength', 0),
        "healing_bonus": fight_value(character, FightPropType.FIGHT_PROP_HEAL_ADD)
        + buffs.get("healing_bonus", 0),
        "incoming_healing_bonus": fight_value(character, FightPropType.FIGHT_PROP_HEALED_ADD)
        + buffs.get("incoming_healing_bonus", 0),
        "physical_damage_bonus": fight_value(character, FightPropType.FIGHT_PROP_PHYSICAL_ADD_HURT)
        + buffs.get('elemental_damage_bonus', {}).get(Element.NONE, 0)
        + equipment.get('physical_damage_bonus', 0),
        "crit_rate": max(0.0, fight_value(character, FightPropType.FIGHT_PROP_CRITICAL, 0.05)
                         + buffs.get("crit_rate", 0) + equipment.get("crit_rate", 0)),
        "crit_damage": max(0.0, fight_value(character, FightPropType.FIGHT_PROP_CRITICAL_HURT, 0.5)
                           + buffs.get("crit_damage", 0) + weapon_crit_damage),
    }
