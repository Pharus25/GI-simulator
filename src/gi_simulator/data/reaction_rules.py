"""Versioned single-target rules shared by validation, gauges and damage.

Simulation boundaries are documented in REACTIONS.md. All
durations here are simulation frames (60 fps); damage bonuses are ratios.
"""
from dataclasses import dataclass
from gi_simulator.models.enums import Reaction as R

RULES_VERSION = '2026-11-15'
# 草原核（gcsim dendrocore）：绽放后 30 帧生成；生成后 300 帧到期（gcsim 亦标为未确认），
# 到期或因数量上限被挤掉后 1 帧爆炸；烈绽放在命中后 1 帧、超绽放在命中后 60 帧造成伤害。
CORE_SPAWN_DELAY = 30
CORE_LIFETIME = 300
CORE_BURST_DELAY = 1
BURGEON_DELAY = 1
HYPERBLOOM_DELAY = 60
CORE_LIMIT = 5
# 感电（gcsim TryAddEC）：首跳在触发后 10 帧，之后每 60 帧一跳；每次跳伤后 6 帧水雷各消耗 0.4U。
EC_FIRST_TICK_DELAY = 10
EC_TICK_INTERVAL = 60
EC_WANE_DELAY = 6
LUNAR_CLOUD_LIFETIME = 330
LUNAR_CLOUD_FIRST_TICK = 9
# 雷击后 2 秒内同一目标不再雷击（gcsim pkg/reactable/lunarcharged.go:251,259 AddStatus 120 帧，StatusIsActive 判断）；
# 按每 6 帧检查时实际间隔为 126 帧。
LUNAR_CLOUD_STRIKE_GATE = 120
LUNAR_CLOUD_EXTRA_DELAY = 36  # 额外雷击（如哥伦比娅突破四）在本次雷击后 36 帧（gcsim）
MOONDRIFT_LIFETIME = 540
MOONDRIFT_HIT_FRAMES = (23, 35, 47)
# 「月兆·满辉」队伍月曜加成持续 20 秒，每 60 帧按施放者当前属性刷新数值（gcsim setupAscendantGleam）。
GLEAM_DURATION_FRAMES = 1200
GLEAM_REFRESH_FRAMES = 60
VORTEX_LIFETIME = 181
POLESTAR_LIFETIME = 360
POLESTAR_INTERVAL = 240
VERDANT_DEW_INTERVAL = 150
# 结晶晶片（gcsim crystallize.Shard）：反应后 23 帧生成，生成 31 帧后才能拾取，存在 15 秒，同时至多 3 枚
# （超出时最早的消失）；拾取后护盾持续 15.1 秒。
SHARD_SPAWN_DELAY = 23
SHARD_PICKUP_DELAY = 31
SHARD_LIFETIME = 900
SHARD_LIMIT = 3
SHARD_SHIELD_FRAMES = 906


@dataclass(frozen=True)
class ReactionDefinition:
    family: str
    elements: frozenset[str]
    element: str | None = None
    multiplier: float = 0
    interval: int = 0
    limit: int = 0
    window: int = 0
    generation_interval: int = 0
    replaces: R | None = None


def definition(family, elements, element=None, multiplier=0, **kwargs):
    return ReactionDefinition(family, frozenset(elements.split()), element, multiplier, **kwargs)


REACTIONS = {
    R.VAPORIZE: definition('amplifying', 'hydro pyro'),
    R.MELT: definition('amplifying', 'cryo pyro'),
    R.FREEZE: definition('state', 'hydro cryo'),
    R.SHATTER: definition('transformative', 'cryo', 'none', 3, limit=2, window=30, generation_interval=12),
    R.OVERLOADED: definition('transformative', 'pyro electro', 'pyro', 2.75, limit=1, window=30, generation_interval=6),
    R.SUPERCONDUCT: definition('transformative', 'cryo electro', 'cryo', 1.5, limit=2, window=30, generation_interval=6),
    R.ELECTRO_CHARGED: definition('transformative', 'hydro electro', 'electro', 2, interval=60, limit=1, window=30),
    R.SWIRL: definition('transformative', 'anemo', multiplier=.6, limit=2, window=30, generation_interval=6),
    R.CRYSTALLIZE: definition('shield', 'geo', interval=60),
    R.BURNING: definition('transformative', 'pyro dendro', 'pyro', .25, interval=15),
    R.BLOOM: definition('transformative', 'hydro dendro', 'dendro', 2, limit=2, window=30),
    R.HYPERBLOOM: definition('transformative', 'hydro dendro electro', 'dendro', 3, limit=2, window=30),
    R.BURGEON: definition('transformative', 'hydro dendro pyro', 'dendro', 3, limit=2, window=30),
    R.QUICKEN: definition('state', 'dendro electro'),
    R.AGGRAVATE: definition('additive', 'dendro electro', 'electro', 1.15),
    R.SPREAD: definition('additive', 'dendro', 'dendro', 1.25),
    R.LUNAR_CHARGED: definition('lunar', 'hydro electro', 'electro', 3, interval=120, replaces=R.ELECTRO_CHARGED),
    R.LUNAR_BLOOM: definition('lunar', 'hydro dendro', 'dendro', 1, replaces=R.BLOOM),
    R.LUNAR_CRYSTALLIZE: definition('lunar', 'hydro geo', 'geo', 1.6, replaces=R.CRYSTALLIZE),
    R.STELLAR_CONDUCT: definition('stellar', 'cryo electro', replaces=R.SUPERCONDUCT, multiplier=1),
    R.STELLAR_SWIRL: definition('stellar', 'cryo anemo', multiplier=.75, replaces=R.SWIRL),
}
VARIANTS = frozenset(r for r, d in REACTIONS.items() if d.replaces)
HIT_REACTIONS = frozenset(r for r, d in REACTIONS.items() if d.family in ('amplifying', 'additive'))
AURA_ELEMENTS = ('pyro', 'hydro', 'electro', 'cryo', 'dendro')
# Explicit priority, independent of dictionary construction order. Frozen and
# burning layers are handled before the underlying ordinary aura as applicable.
PRIORITIES = {
    'pyro': ('electro', 'cryo', 'hydro', 'quicken', 'dendro'),
    'hydro': ('pyro', 'cryo', 'quicken', 'dendro', 'electro'),
    'cryo': ('electro', 'pyro', 'hydro'),
    'electro': ('pyro', 'hydro', 'cryo', 'dendro'),
    'dendro': ('electro', 'pyro', 'hydro'),
    'anemo': ('electro', 'pyro', 'hydro', 'cryo'),
    'geo': ('electro', 'hydro', 'pyro', 'cryo'),
}
# Gauge consumption per input U, deliberately independent of damage factors.
GAUGE_RULES = {
    ('pyro', 'hydro'): (R.VAPORIZE, .5), ('hydro', 'pyro'): (R.VAPORIZE, 2.),
    ('pyro', 'cryo'): (R.MELT, 2.), ('cryo', 'pyro'): (R.MELT, .5),
    ('hydro', 'cryo'): (R.FREEZE, 1.), ('cryo', 'hydro'): (R.FREEZE, 1.),
    ('hydro', 'electro'): (R.ELECTRO_CHARGED, 0.), ('electro', 'hydro'): (R.ELECTRO_CHARGED, 0.),
    ('pyro', 'electro'): (R.OVERLOADED, 1.), ('electro', 'pyro'): (R.OVERLOADED, 1.),
    ('cryo', 'electro'): (R.SUPERCONDUCT, 1.), ('electro', 'cryo'): (R.SUPERCONDUCT, 1.),
    ('hydro', 'dendro'): (R.BLOOM, .5), ('dendro', 'hydro'): (R.BLOOM, 2.),
    ('hydro', 'quicken'): (R.BLOOM, .5),
    ('pyro', 'dendro'): (R.BURNING, 0.), ('dendro', 'pyro'): (R.BURNING, 0.),
    ('pyro', 'quicken'): (R.BURNING, 0.),
    ('electro', 'dendro'): (R.QUICKEN, 1.), ('dendro', 'electro'): (R.QUICKEN, 1.),
    **{('anemo', e): (R.SWIRL, .5) for e in ('pyro', 'hydro', 'electro', 'cryo')},
    **{('geo', e): (R.CRYSTALLIZE, .5) for e in ('pyro', 'hydro', 'electro', 'cryo')},
}


def event_elements(reaction, aura_element=None):
    result = set(REACTIONS[reaction].elements)
    if reaction in (R.SWIRL, R.CRYSTALLIZE):
        result.add(aura_element)
    return sorted(result)


def valid_elements(reaction, elements):
    names = set(elements)
    if len(names) != len(elements):
        return False
    if reaction in (R.SWIRL, R.CRYSTALLIZE):
        return (len(names) == 2 and REACTIONS[reaction].elements <= names
                and bool(names & {'pyro', 'hydro', 'cryo', 'electro'}))
    # Older external Spread notifications included Electro. Accept their wire
    # shape, but internally emitted Spread contains only Dendro (e.g. Scroll).
    if reaction == R.SPREAD and names == {'dendro', 'electro'}:
        return True
    return names == REACTIONS[reaction].elements


def variant(reaction, aura_element, enabled):
    for candidate in sorted(enabled, key=lambda r: r.value):
        rule = REACTIONS[candidate]
        if rule.replaces != reaction:
            continue
        if candidate == R.LUNAR_CRYSTALLIZE and aura_element != 'hydro':
            continue
        if candidate == R.STELLAR_SWIRL and aura_element != 'cryo':
            continue
        return candidate
    return reaction
