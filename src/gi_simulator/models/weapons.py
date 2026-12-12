"""Serializable weapon selection, separate from Enka's equipped panel."""
from pydantic import Field, field_validator, model_validator

from .base import StrictModel
from gi_simulator.data.weapons import resolve_weapon, supports_always_proc, validate_progression


class WeaponBuild(StrictModel):
    key: str
    level: int = Field(default=90, strict=True)
    ascension: int = Field(default=6, strict=True)
    refinement: int = Field(default=1, strict=True)
    # 概率触发的被动（西风、祭礼系列）改为必定触发：在场命中且冷却就绪就触发，不看概率，西风也不要求暴击。
    always_proc: bool = Field(default=False, strict=True)

    @field_validator('key', mode='before')
    @classmethod
    def normalize_key(cls, value):
        return resolve_weapon(value)

    @model_validator(mode='after')
    def check_progression(self):
        validate_progression(self.level, self.ascension, self.refinement)
        if self.always_proc and not supports_always_proc(self.key):
            raise ValueError(f'Weapon {self.key} has no chance-based passive for always_proc')
        return self

    def to_display_dict(self) -> dict:
        from gi_simulator.equipment.weapons.builds import weapon_summary
        return weapon_summary(self)

    def to_display_json(self, *, indent: int | None = 2) -> str:
        import json
        return json.dumps(self.to_display_dict(), ensure_ascii=False, indent=indent)


def validate_weapon_target(character, weapon):
    if weapon is None:
        return
    from enka.enums.gi import FightPropType
    from gi_simulator.data.upstream import read_character_weapon_type

    if getattr(character, 'weapon', None) is not None or FightPropType.FIGHT_PROP_CUR_ATTACK in character.stats:
        raise ValueError('Character already has a weapon or final attack panel; use load_character() to configure a weapon')
    weapon_type = read_character_weapon_type(character.id, name=character.name)
    from gi_simulator.data.weapons import WEAPON_IDENTITIES
    required = WEAPON_IDENTITIES[weapon.key][1]
    if weapon_type is None or weapon_type != required:
        raise ValueError(f'Weapon requires a character with matching weapon type ({required})')
