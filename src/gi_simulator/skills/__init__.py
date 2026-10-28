"""Handwritten character skills: damage components and full actions."""
from gi_simulator.models.actions import ActionEffects, ActionRequest
from . import escoffier, skirk, furina
from gi_simulator.models.skill import Skill

__all__ = ['escoffier', 'skirk', 'furina']

CHARACTER_SKILLS = {'escoffier': escoffier, 'skirk': skirk, 'furina': furina}


def resolve_action(request: ActionRequest) -> ActionEffects:
    from .escoffier_constellations import prepare_constellations

    if isinstance(request.action, Skill):
        effects = ActionEffects(damages=[request.action])
    else:
        try:
            module = CHARACTER_SKILLS[request.action.character_key]
        except KeyError as exc:
            raise ValueError(f'Unsupported action character: {request.action.character_key}') from exc
        effects = module.build_effects(request)
    prepare_constellations(request, effects)
    return effects


def resolve_damage_skill(skill, character, constellation):
    if skill.source is None:
        return skill
    module = CHARACTER_SKILLS.get(skill.source.character_key)
    if module is None:
        return skill
    return module.resolve_constellation_skill(skill, character, constellation)


def constellation_additive_damage(request, skill, report):
    from .escoffier_constellations import c2_additive_damage
    return c2_additive_damage(request, skill, report)


def team_skill_bonus(request):
    elements = {m.character.element.name for m in request.party}
    return int(any(m.character.id == skirk.CHARACTER_ID for m in request.party)
               and elements == {'CRYO', 'HYDRO'})


def apply_party_talent_bonus(request):
    """Tagged single hits need party resolution here; role actions resolve it locally.

    Never rewrite SkillAction.level: periodic effects must retain the caller's base
    level, otherwise each follow-up would add the utility talent again.
    """
    action = request.action
    if not isinstance(action, Skill) or not action.source or action.source.level_mode != 'base':
        return
    module = CHARACTER_SKILLS.get(action.source.character_key)
    rule = module._DAMAGE_COMPONENTS.get(action.source.key) if module else None
    if rule and rule[0] == 'combat2' and team_skill_bonus(request):
        request.action = action.model_copy(deep=True)
        request.action.source.level = min(15, action.source.level + 1)


def effective_talent_level(skill, character, override=None):
    from gi_simulator.models.constellations import constellation_level
    source = skill.source
    if source is None or source.character_id != character.id:
        return None
    module = CHARACTER_SKILLS.get(source.character_key)
    rule = module._DAMAGE_COMPONENTS.get(source.key) if module else None
    if rule is None:
        return None
    return module.talent_level(rule[0], source.level, constellation_level(character, override), source.level_mode)


def collect_character_buffs(request, index):
    from . import furina_state
    providers = {'furina': furina_state.buffs}
    return [buff for provider in providers.values() for buff in provider(request, index)]
