"""Select and copy provenance from the inputs already used by a calculation."""
from gi_simulator.models.trace import BuffUsage, BuffOrigin


RESISTANCE_FIELDS = {'resistance_shred', 'elemental_resistance_shred'}
CRIT_RATE_FIELDS = {'crit_rate'}
CRIT_DAMAGE_FIELDS = {'crit_damage', 'elemental_crit_damage'}


def scaling_fields(stat):
    return {'elemental_mastery'} if stat == 'elemental_mastery' else {
        f'{stat}_percent', f'flat_{stat}'} if stat else set()


def select_usages(usages, fields, *, timing=None):
    selected = []
    for usage in usages or ():
        values = {key: value for key, value in usage.values.items() if key in fields}
        if values:
            copied = usage.model_copy(deep=True)
            copied.values = values
            if timing is not None:
                copied.timing = timing
            selected.append(copied)
    return selected


def modifier_usages(modifiers, reaction, origin, element, recipient, totals, *, fields=None):
    """Use the formula's resolved selectors/overrides, without re-running any hook."""
    matching = [m for m in modifiers if m.matches(reaction, origin, element)]
    allowed = set(fields) if fields is not None else {
        'damage_bonus', 'base_damage_bonus', 'additive_base_damage', 'flat_damage', 'crit_rate',
        'crit_damage', 'elevation', 'allow_crit', 'fixed_crit_rate', 'fixed_crit_damage'}
    fixed_winner = next((i for i, m in enumerate(matching)
                        if m.fixed_crit_damage is not None
                        and m.fixed_crit_damage == totals['fixed_crit_damage']), None)
    result = []
    for index, modifier in enumerate(matching):
        values = {}
        for name in ('damage_bonus', 'base_damage_bonus', 'additive_base_damage', 'flat_damage',
                     'crit_rate', 'crit_damage', 'elevation', 'allow_crit',
                     'fixed_crit_rate', 'fixed_crit_damage'):
            value = getattr(modifier, name)
            if name not in allowed or value is None:
                continue
            if name == 'fixed_crit_damage' and index != fixed_winner:
                continue
            # Explicit zero is significant for a fixed CRIT override.
            if value or name.startswith('fixed_'):
                values['reaction.' + name] = float(value)
        if values:
            result.append(BuffUsage(name=modifier.name or '反应修正',
                origin=modifier.origin or BuffOrigin(source='external'), recipient_id=recipient,
                values=values, element=element.name.lower(), timing=modifier.timing))
    return result


def reaction_usages(contributor, request, totals, *, can_crit):
    fields = {'elemental_mastery', *RESISTANCE_FIELDS}
    if request.origin == 'direct':
        fields.update(scaling_fields(contributor.scaling_stat))
    if can_crit and totals['fixed_crit_rate'] is None:
        fields.update(CRIT_RATE_FIELDS)
    if can_crit and totals['fixed_crit_damage'] is None:
        fields.update(CRIT_DAMAGE_FIELDS)
    usages = select_usages(contributor.buff_usages, fields)
    modifier_fields = {'damage_bonus', 'base_damage_bonus', 'additive_base_damage', 'flat_damage', 'elevation'}
    if can_crit:
        modifier_fields.update({'crit_rate', 'crit_damage', 'allow_crit', 'fixed_crit_rate', 'fixed_crit_damage'})
    return usages + modifier_usages(contributor.modifiers, request.reaction, request.origin,
        request.element, contributor.source_id, totals, fields=modifier_fields)


def hit_modifier_usages(request, recipient):
    """Explicit role labels when available, generic labels for custom scalar inputs."""
    provided = request.modifier_usages
    result = []
    for name, label, default in (
        ('talent_multiplier', '角色倍率修正', 1),
        ('additive_base_damage', '外部附加基础伤害', 0),
        ('resource_multiplier', '资源附加倍率', 0),
    ):
        value = getattr(request, name)
        if value == default:
            continue
        entries = select_usages(provided, {name})
        result.extend(entries or [BuffUsage(name=label, recipient_id=recipient,
                                           values={name: value}, category='modifier')])
    return result
