"""Shared skill construction and talent progression for handwritten characters."""
from dataclasses import dataclass, field

from gi_simulator.data.skill_data import read_damage_skill
from gi_simulator.data.upstream import read_json, validate_skill_arrays
from gi_simulator.models.constellations import constellation_level
from gi_simulator.models.skill import Skill, SkillSource
from gi_simulator.catalog.characters import CharacterIdentity


@dataclass(frozen=True)
class DamageComponent:
    combat: str | None
    parameter: str | None
    element: str
    scaling_stat: str = 'attack'
    damage_type: str | None = None
    fixed_multiplier: float | None = None  # Percentage points, like Skill input.
    name: str | None = None

    @property
    def rule(self):
        return self.combat, self.parameter, self.element, self.scaling_stat


@dataclass(frozen=True)
class CharacterDefinition:
    key: str
    character_id: int
    components: dict[str, DamageComponent]
    talent_upgrades: dict[str, int] = field(default_factory=lambda: {'combat2': 3, 'combat3': 5})
    extra_parameters: dict[str, tuple[str, str]] = field(default_factory=dict)
    # An explicit export layout preserves aliases and grouped multi-hit parameters.
    # With no layout, export all upstream damage components plus extra parameters.
    parameter_layout: dict[str, str | list] | None = None

    @classmethod
    def for_character(cls, character: CharacterIdentity, components, **options):
        return cls(character.key, character.character_id, components, **options)

    def action(self, key, level=10, level_mode='base'):
        """Build an action with the same identity as this definition's damage components."""
        from gi_simulator.models.actions import SkillAction
        return SkillAction(character_key=self.key, character_id=self.character_id,
                           key=key, level=level, level_mode=level_mode)

    def talent_level(self, combat, level, constellation, mode, *, team_bonus=0):
        if mode == 'final':
            return level
        threshold = self.talent_upgrades.get(combat)
        return min(15, level + (team_bonus if combat == 'combat2' else 0)
                   + (3 if threshold is not None and constellation >= threshold else 0))

    def action_level(self, request, combat):
        from . import team_skill_bonus
        caster = request.party[request.caster_index]
        return self.talent_level(combat, request.action.level,
            constellation_level(caster.character, caster.constellation), request.action.level_mode,
            team_bonus=team_skill_bonus(request))

    def parameter(self, combat, parameter, level, *, directory=None):
        if type(level) is not int or not 1 <= level <= 15:
            raise ValueError('Skill level must be an integer from 1 to 15')
        values = read_json('stats/talents.json', directory, keys=(self.key, combat, parameter))
        validate_skill_arrays({parameter: values})
        return values[level - 1]

    def parameter_source(self, name):
        """Resolve a semantic name from the character's single parameter declaration."""
        if name in self.extra_parameters:
            if name in self.components:
                raise ValueError(f'Duplicate parameter name: {name}')
            return self.extra_parameters[name]
        component = self.components[name]
        if component.fixed_multiplier is not None:
            raise ValueError(f'Fixed damage component has no upstream parameter: {name}')
        return component.combat, component.parameter

    def named_parameter(self, name, level, *, directory=None):
        combat, parameter = self.parameter_source(name)
        return self.parameter(combat, parameter, level, directory=directory)

    def export_parameters(self, values):
        """Build the public array layout from one character's upstream talent record."""
        if set(self.extra_parameters) & set(self.components):
            raise ValueError('Duplicate parameter names between damage and extra parameters')
        layout = self.parameter_layout
        if layout is None:
            names = [name for name, component in self.components.items()
                     if component.fixed_multiplier is None]
            layout = {name: name for name in [*names, *self.extra_parameters]}

        def select(binding):
            if isinstance(binding, str):
                combat, parameter = self.parameter_source(binding)
                return values[combat][parameter]
            if isinstance(binding, list):
                return [select(item) for item in binding]
            raise ValueError('Parameter layout entries must be names or nested lists of names')

        return {alias: select(binding) for alias, binding in layout.items()}

    def damage(self, key, level=10, level_mode='base'):
        level = 10 if level is None else level
        if type(level) is not int or not 1 <= level <= 15:
            raise ValueError('Skill level must be an integer from 1 to 15')
        component = self.components[key]
        source = SkillSource(character_id=self.character_id, character_key=self.key,
                             key=key, level=level, level_mode=level_mode)
        if component.fixed_multiplier is not None:
            skill = Skill(name=component.name, multiplier=component.fixed_multiplier,
                          element=component.element, scaling_stat=component.scaling_stat)
        else:
            skill = read_damage_skill(self.key, component.rule, level=level)
        skill.source, skill.damage_type = source, component.damage_type
        return skill

    def effective_level(self, skill, character, override=None):
        source = skill.source
        if source is None or source.character_id != character.id or source.character_key != self.key:
            return None
        SkillSource.model_validate(source.model_dump())
        component = self.components[source.key]
        if component.fixed_multiplier is not None:
            return None
        return self.talent_level(component.combat, source.level,
                                 constellation_level(character, override), source.level_mode)

    def resolve_skill(self, skill, character, override=None):
        level = self.effective_level(skill, character, override)
        if level is None:
            return skill
        return skill.model_copy(deep=True, update={
            'multiplier': self.damage(skill.source.key, level, 'final').multiplier})

    def validate_components(self, directory):
        for component in self.components.values():
            if component.fixed_multiplier is None:
                read_damage_skill(self.key, component.rule, directory=directory)
        for name in self.extra_parameters:
            self.named_parameter(name, 1, directory=directory)
