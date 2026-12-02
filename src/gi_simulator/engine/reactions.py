"""Pure formulas shared by single hits and timed reactions; no battle state."""
from enka.enums.gi import Element

from gi_simulator.models.enums import Reaction


AMPLIFYING_BASE_MULTIPLIERS = {
    (Reaction.VAPORIZE, Element.PYRO): 1.5,
    (Reaction.VAPORIZE, Element.HYDRO): 2.0,
    (Reaction.MELT, Element.CRYO): 1.5,
    (Reaction.MELT, Element.PYRO): 2.0,
}
AMPLIFYING_MASTERY_FACTOR = 2.78
AMPLIFYING_MASTERY_OFFSET = 1400
SHATTER_MULTIPLIER = 3
SHATTER_MASTERY_FACTOR = 16
SHATTER_MASTERY_OFFSET = 2000
MAX_REACTION_LEVEL = 100

REACTION_LEVEL_BASE = (
    17.165606, 18.535048, 19.904854, 21.274902, 22.6454, 24.649612, 26.640642, 28.868587,
    31.36768, 34.143345, 37.201, 40.66, 44.446667, 48.56352, 53.74848, 59.081898,
    64.420044, 69.72446, 75.12314, 80.58478, 86.11203, 91.70374, 97.24463, 102.812645,
    108.40956, 113.20169, 118.102905, 122.97932, 129.72733, 136.29291, 142.67085, 149.02902,
    155.41699, 161.8255, 169.10631, 176.51808, 184.07274, 191.70952, 199.55692, 207.38205,
    215.3989, 224.16566, 233.50217, 243.35057, 256.06308, 268.5435, 281.52606, 295.01364,
    309.0672, 323.6016, 336.75754, 350.5303, 364.4827, 378.61917, 398.6004, 416.39825,
    434.387, 452.95105, 472.60623, 492.8849, 513.56854, 539.1032, 565.51056, 592.53876,
    624.4434, 651.47015, 679.4968, 707.79407, 736.67145, 765.64026, 794.7734, 824.67737,
    851.1578, 877.74207, 914.2291, 946.74677, 979.4114, 1011.223, 1044.7917, 1077.4437,
    1109.9976, 1142.9766, 1176.3695, 1210.1844, 1253.8357, 1288.9528, 1325.4841, 1363.4569,
    1405.0974, 1446.8535, 1462.788, 1475.6956, 1497.9644, 1516.9423, 1561.468, 1593.5062,
    1621.0258, 1643.8679, 1662.1382, 1674.8092, 2084.6357, 2139.0503, 2193.2134, 2234.1733,
    2284.8242, 2303.8215, 2322.88, 2341.9995, 2361.1807, 2380.4233, 2399.7278, 2419.0942,
    2438.5225, 2458.0132, 2491.481, 2515.0237, 2538.6436, 2562.3406, 2586.115, 2609.9673,
    2633.8972, 2657.905, 2681.9912, 2706.1558, 2730.399, 2740.8057, 2751.238, 2761.696,
    2772.1797, 2782.689, 2793.2239, 2803.7847, 2814.3713, 2824.984, 2835.6223, 2846.2866,
    2856.9773, 2867.6938, 2878.4368, 2889.2056, 2900.001, 2910.8225, 2921.6704, 2932.545,
    2943.4458, 2954.3733, 2965.3271, 2976.3079, 2987.3152, 2998.3494, 3009.4102, 3020.498,
    3031.6128, 3042.7544, 3053.923, 3065.119, 3076.3418, 3087.5918, 3098.8691, 3110.1738,
    3121.5056, 3132.865, 3144.252, 3155.6663, 3167.108, 3178.5774, 3190.0747, 3201.5996,
    3213.152, 3224.7327, 3236.341, 3247.9773, 3259.6416, 3271.334, 3283.0544, 3294.803,
    3306.5798, 3318.3848, 3330.218, 3342.0798, 3353.97, 3365.8887, 3377.8357, 3389.8115,
    3401.816, 3413.8489, 3425.911, 3438.0015, 3450.1208, 3462.2693, 3474.4465, 3486.6528,
    3498.8884, 3511.1528, 3523.4465, 3535.623, 3547.975, 3560.3562, 3572.7668, 3585.207,
)


def amplifying_multiplier(
    reaction: Reaction | None,
    element: Element,
    mastery: float,
    reaction_bonus: float,
) -> float:
    """Return the Vaporize/Melt multiplier; reaction_bonus is a ratio."""
    if reaction is None:
        return 1.0
    if reaction not in (Reaction.VAPORIZE, Reaction.MELT):
        raise ValueError('Skill damage supports only vaporize/melt; use ReactionEvent for other reactions')

    try:
        base_multiplier = AMPLIFYING_BASE_MULTIPLIERS[(reaction, element)]
    except KeyError as exc:
        raise ValueError(
            f"{reaction.value} cannot be triggered by a {element.name.lower()} hit"
        ) from exc

    mastery_bonus = (
        AMPLIFYING_MASTERY_FACTOR * mastery / (mastery + AMPLIFYING_MASTERY_OFFSET)
        if mastery else 0.0
    )
    return base_multiplier * (1 + mastery_bonus + reaction_bonus)


def shatter_base_damage(level: int, mastery: float) -> float:
    """Return pre-resistance damage for a validated character level and mastery.

    Preserve the battle adapter's level-100 cap even though the table extends
    further. Shatter does not use skill damage bonuses, defense or critical hits.
    """
    return transformative_base_damage(Reaction.SHATTER, level, mastery)


def level_multiplier(level):
    if type(level) is not int or level < 1:
        raise ValueError('Reaction level must be a positive integer')
    return REACTION_LEVEL_BASE[min(level, MAX_REACTION_LEVEL) - 1]


def transformative_base_damage(reaction, level, mastery, bonus=0):
    from gi_simulator.data.reaction_rules import REACTIONS
    rule = REACTIONS[reaction]
    if rule.family != 'transformative':
        raise ValueError('Expected a transformative reaction')
    return rule.multiplier * level_multiplier(level) * (1 + 16 * mastery / (2000 + mastery) + bonus)


def additive_base_damage(reaction, level, mastery, bonus=0):
    from gi_simulator.data.reaction_rules import REACTIONS
    rule = REACTIONS[reaction]
    if rule.family != 'additive':
        raise ValueError('Expected an additive reaction')
    return rule.multiplier * level_multiplier(level) * (1 + 5 * mastery / (1200 + mastery) + bonus)


def crystallize_shield_parts(level, mastery):
    """结晶护盾的基础吸收量与元素精通带来的护盾强效（百分数；gcsim 在受击时与其他护盾强效相加）。"""
    from gi_simulator.data.crystallize import SHIELD_LEVEL_BASE
    level_multiplier(level)  # shared level validation
    return SHIELD_LEVEL_BASE[min(level, 100) - 1], 100 * (40 / 9) * mastery / (1400 + mastery)


def crystallize_shield(level, mastery):
    """不计其他护盾强效时的结晶护盾吸收量。"""
    base, bonus = crystallize_shield_parts(level, mastery)
    return base * (1 + bonus / 100)


def modifier_totals(modifiers, reaction, origin, element):
    names = ('damage_bonus', 'base_damage_bonus', 'additive_base_damage', 'flat_damage', 'crit_rate', 'crit_damage',
             'elevation')
    matching = [m for m in modifiers if m.matches(reaction, origin, element)]
    fixed_rates = [m.fixed_crit_rate for m in matching if m.fixed_crit_rate is not None]
    fixed_damage = [m.fixed_crit_damage for m in matching if m.fixed_crit_damage is not None]
    return {**{name: sum(getattr(m, name) for m in matching) for name in names},
            'allow_crit': any(m.allow_crit for m in matching) or bool(fixed_rates or fixed_damage),
            'fixed_crit_rate': sum(fixed_rates) if fixed_rates else None,
            'fixed_crit_damage': max(fixed_damage) if fixed_damage else None}


def _ranked_damage(contributions, critical, weights):
    ranked = sorted(zip(contributions, critical),
                    key=lambda item: (-(item[0].critical if item[1] else item[0].non_critical), item[0].source_id))
    attribution = {c.source_id: (c.critical if crit else c.non_critical) * weight
                   for (c, crit), weight in zip(ranked, weights)}
    return sum(attribution.values()), ranked[0][1], attribution


def calculate_reaction_damage(request):
    """Compute exact expected ranked damage without consuming any RNG draws."""
    from itertools import product
    from gi_simulator.data.reaction_rules import REACTIONS
    from gi_simulator.models.reactions import ReactionContribution, ReactionDamageBreakdown, ReactionDamageResult
    from .damage import resistance_multiplier, critical_results
    from .buff_usage import reaction_usages
    rule = REACTIONS[request.reaction]
    special = rule.family in ('lunar', 'stellar')
    coefficient = request.coefficient
    if coefficient is None:
        coefficient = 1 if request.origin == 'direct' and request.reaction == Reaction.STELLAR_SWIRL else rule.multiplier
    contributions = []
    for c in sorted(request.contributors, key=lambda c: c.source_id):
        mods = modifier_totals(c.modifiers, request.reaction, request.origin, request.element)
        mastery = (6 if special else 16) * c.mastery / (2000 + c.mastery)
        base = c.base_damage if request.origin == 'direct' else level_multiplier(c.level)
        outside = rule.family == 'stellar'
        raw = (base * (1 if outside else coefficient) * max(0, 1 + mods['base_damage_bonus'])
               * max(0, 1 + mastery + mods['damage_bonus']) + mods['additive_base_damage'])
        if outside:
            raw *= coefficient
        raw += mods['flat_damage']
        res = resistance_multiplier(c.resistance)
        noncrit = raw * max(0, 1 + mods['elevation']) * res * request.amplifying_multiplier * c.amplifying_multiplier
        can_crit = special or mods['allow_crit']
        critical_rate = (c.crit_rate if mods['fixed_crit_rate'] is None else mods['fixed_crit_rate']) + mods['crit_rate']
        critical_damage = max(0, (c.crit_damage if mods['fixed_crit_damage'] is None else mods['fixed_crit_damage']) + mods['crit_damage'])
        rate, crit, _ = critical_results(noncrit, critical_rate if can_crit else 0, critical_damage if can_crit else 0)
        contributions.append(ReactionContribution(source_id=c.source_id, non_critical=noncrit,
            critical=crit, crit_rate=rate, crit_damage=critical_damage if can_crit else 0,
            base_damage=base, mastery_bonus=mastery, resistance_multiplier=res,
            modifiers={k: v for k, v in mods.items() if k != 'allow_crit' and v is not None},
            buff_usages=reaction_usages(c, request, mods, can_crit=can_crit)))
    weights = ([.6, .3, .05, .05] if special and request.origin == 'indirect' else [1.])[:len(contributions)]
    expected = crit_probability = 0.
    for outcomes in product((False, True), repeat=len(contributions)):
        probability = 1.
        for c, crit in zip(contributions, outcomes):
            probability *= c.crit_rate if crit else 1 - c.crit_rate
        amount, iscrit, _ = _ranked_damage(contributions, outcomes, weights)
        expected += probability * amount
        crit_probability += probability * iscrit
    noncrit = _ranked_damage(contributions, [False] * len(contributions), weights)[0]
    critical = _ranked_damage(contributions, [True] * len(contributions), weights)[0]
    return ReactionDamageResult(non_critical=noncrit, critical=critical, expected=expected,
        effective_crit_rate=crit_probability, effective_crit_damage=critical / noncrit - 1 if noncrit else 0,
        contributions=contributions, breakdown=ReactionDamageBreakdown(reaction=request.reaction,
            origin=request.origin, element=request.element, reaction_multiplier=coefficient,
            amplifying_multiplier=request.amplifying_multiplier, weights=weights, variant=request.variant))


def expected_reaction_attribution(result):
    """Expected damage per contributor over all crit outcomes; the shares sum to ``result.expected``."""
    from itertools import product
    contributions, weights = result.contributions, result.breakdown.weights
    shares = {c.source_id: 0. for c in contributions}
    for outcomes in product((False, True), repeat=len(contributions)):
        probability = 1.
        for c, crit in zip(contributions, outcomes):
            probability *= c.crit_rate if crit else 1 - c.crit_rate
        if probability:
            for owner, amount in _ranked_damage(contributions, outcomes, weights)[2].items():
                shares[owner] += probability * amount
    return {owner: amount for owner, amount in shares.items() if amount}


def roll_reaction_damage(result, rng):
    """Draw in stable contributor order, then rank realized outcomes."""
    outcomes = [c.crit_rate > 0 and rng.random() < c.crit_rate for c in result.contributions]
    amount, critical, attribution = _ranked_damage(result.contributions, outcomes, result.breakdown.weights)
    return result.model_copy(update=dict(amount=amount, critical_hit=critical, attribution=attribution))
