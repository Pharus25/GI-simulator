"""Convert artifact main stats, substats, and static set bonuses to buffs."""
from enka.enums.gi import Element
from enka.models.gi import Character

from gi_simulator.data.artifacts import set_effects
from gi_simulator.models.artifacts import ArtifactBuild, validate_artifact_target
from gi_simulator.models.buffs import Buff
from .builds import _validated


ELEMENTS = dict(zip(('pyro', 'hydro', 'anemo', 'electro', 'dendro', 'cryo', 'geo', 'physical'),
                    (Element.PYRO, Element.HYDRO, Element.ANEMO, Element.ELECTRO,
                     Element.DENDRO, Element.CRYO, Element.GEO, Element.NONE)))


def artifact_buffs(build: ArtifactBuild | None, character: Character) -> list[Buff]:
    """Return independent modifiers; the normal buff resolver applies hit filters."""
    if build is None:
        return []
    validate_artifact_target(character, build)
    build = _validated(build)
    totals = dict(build.substats)
    for piece in build.pieces:
        totals[piece.main_stat] = totals.get(piece.main_stat, 0) + piece.main_value
    values, elements = {}, {}
    for key, value in totals.items():
        if key.endswith('_damage_bonus'):
            elements[ELEMENTS[key.removesuffix('_damage_bonus')]] = value
        else:
            values[key] = value
    buffs = [Buff(name='圣遗物主副词条', elemental_damage_bonus=elements, **values)]
    for key, count in build.sets.items():
        for rule in set_effects(key, count)['automatic']:
            buffs.append(Buff(name=f"{key} {rule['pieces']}件套",
                              damage_types=rule['damage_types'], **rule['stats']))
    return buffs
