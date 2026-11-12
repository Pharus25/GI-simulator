"""Convert artifact main stats, substats, and static set bonuses to buffs."""
from enka.enums.gi import Element
from enka.models.gi import Character

from gi_simulator.data.artifacts import set_effects
from gi_simulator.models.artifacts import ArtifactBuild, validate_artifact_target
from gi_simulator.models.buffs import Buff
from .builds import validated_artifact_build
from ..explanation import collected


MECHANISMS = ({
    'id': 'artifact:stats.main_substats',
    'source': 'artifact:stats',
    'name': '圣遗物主副词条',
    'phase': 'collect',
    'condition': '角色装备了有效圣遗物配置',
    'effect': '汇总各部位主词条与副词条总量，形成独立属性修饰；元素伤害加成按元素保存',
    'implementation': 'gi_simulator.equipment.artifacts.stats:artifact_buffs',
},)

ELEMENTS = dict(zip(('pyro', 'hydro', 'anemo', 'electro', 'dendro', 'cryo', 'geo', 'physical'),
                    (Element.PYRO, Element.HYDRO, Element.ANEMO, Element.ELECTRO,
                     Element.DENDRO, Element.CRYO, Element.GEO, Element.NONE)))


def artifact_buffs(build: ArtifactBuild | None, character: Character) -> list[Buff]:
    """Return independent modifiers; the normal buff resolver applies hit filters."""
    if build is None:
        return []
    validate_artifact_target(character, build)
    build = validated_artifact_build(build)
    totals = dict(build.substats)
    for piece in build.pieces:
        totals[piece.main_stat] = totals.get(piece.main_stat, 0) + piece.main_value
    values, elements = {}, {}
    for key, value in totals.items():
        if key.endswith('_damage_bonus'):
            elements[ELEMENTS[key.removesuffix('_damage_bonus')]] = value
        else:
            values[key] = value
    buffs = [collected(Buff(name='圣遗物主副词条', elemental_damage_bonus=elements, **values),
                       'artifact:stats', 'main_substats', owner_id=character.id)]
    for key, count in build.sets.items():
        for rule in set_effects(key, count)['automatic']:
            buffs.append(collected(Buff(name=f"{key} {rule['pieces']}件套",
                              damage_types=rule['damage_types'], **rule['stats']),
                f'artifact:{key}', f"static_{rule['pieces']}pc", owner_id=character.id))
    return buffs
