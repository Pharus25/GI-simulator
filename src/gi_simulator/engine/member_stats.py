"""Party context adapter for the shared combat-stat resolver."""
from .stats import resolve_combat_stats


def resolve_member_snapshot(request, index, *, damage_type=None, element=None, extra_buffs=(), non_extra=False,
                            stats_only=False):
    from .snapshots import member_inputs
    member = request.party[index]
    buffs, equipment_state, off_field, snapshotted = member_inputs(request, index)
    return resolve_combat_stats(
        member.character, [*buffs, *extra_buffs],
        weapon=member.weapon, artifacts=member.artifacts, off_field=off_field,
        equipment_state=equipment_state, damage_type=damage_type, element=element,
        equipment_snapshot=snapshotted, non_extra=non_extra, stats_only=stats_only)


def collect_member_buffs(request, index):
    return list(resolve_member_snapshot(request, index).buffs)


def resolve_member_stats(request, index, *, non_extra=False):
    """队员当前面板；``non_extra`` 只算非 Extra 属性（gcsim ``NonExtraStat``，见 ``Buff.extra``）。"""
    return resolve_member_snapshot(request, index, non_extra=non_extra, stats_only=True).stats


PANEL_ELEMENTS = ('pyro', 'hydro', 'anemo', 'electro', 'dendro', 'cryo', 'geo')


def member_panel(request, index):
    """角色面板（与游戏属性界面一致的口径）：当前状态下的属性与各元素伤害加成，百分比以小数表示。

    本元素伤害加成总是列出，其余元素与物理、治疗加成只在非零时列出。
    """
    from enka.enums.gi import Element
    from .damage import ELEMENT_DAMAGE_PROPS
    from .stats import fight_value
    snapshot = resolve_member_snapshot(request, index)
    character = request.party[index].character
    stats, totals = snapshot.stats, snapshot.totals
    panel = {name: stats[name] for name in ('hp', 'attack', 'defense', 'elemental_mastery',
                                             'energy_recharge', 'crit_rate', 'crit_damage')}
    own = character.element.name.lower()
    bonuses = totals.get('elemental_damage_bonus', {})
    for name in PANEL_ELEMENTS:
        element = Element[name.upper()]
        value = (fight_value(character, ELEMENT_DAMAGE_PROPS[element])
                 + totals.get('all_elemental_damage_bonus', 0) + bonuses.get(element, 0))
        if value or name == own:
            panel[f'{name}_damage_bonus'] = value
    for name in ('physical_damage_bonus', 'healing_bonus'):
        if stats[name]:
            panel[name] = stats[name]
    return panel
