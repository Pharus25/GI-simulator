"""Built-in registration metadata. All implementation references are lazy."""
from gi_simulator.catalog.characters import ESCOFFIER, SKIRK, FURINA, VODYANITSA
from .registry import (
    CharacterRegistration, EquipmentRegistration, WeaponMetadata,
    register_character, register_equipment,
)


def install():
    register_character(CharacterRegistration.for_character(
        ESCOFFIER,
        module='gi_simulator.skills.escoffier.actions',
        definition_loader='gi_simulator.skills.escoffier.actions:DEFINITION',
        hooks_loader='gi_simulator.skills.escoffier.actions:combat_hooks',
        state_model='gi_simulator.skills.escoffier.models:EscoffierState',
        report_model='gi_simulator.models.constellations:ConstellationResult',
        validate_data='gi_simulator.skills.escoffier.actions:validate_data',
        energy_max=None,
        constellation_id=11201,
    ))
    register_character(CharacterRegistration.for_character(
        SKIRK,
        module='gi_simulator.skills.skirk.actions',
        definition_loader='gi_simulator.skills.skirk.actions:DEFINITION',
        hooks_loader='gi_simulator.skills.skirk.actions:combat_hooks',
        state_model='gi_simulator.skills.skirk.models:SkirkState',
        report_model=None,
        validate_data='gi_simulator.skills.skirk.actions:validate_data',
        energy_max=0,
        constellation_id=11401,
        input_model='gi_simulator.skills.skirk.models:SkirkInputs',
        hit_input_model='gi_simulator.skills.skirk.models:SkirkHitInputs',
    ))
    register_character(CharacterRegistration.for_character(
        FURINA,
        module='gi_simulator.skills.furina.actions',
        definition_loader='gi_simulator.skills.furina.actions:DEFINITION',
        hooks_loader='gi_simulator.skills.furina.actions:combat_hooks',
        state_model='gi_simulator.skills.furina.models:FurinaState',
        report_model=None,
        validate_data='gi_simulator.skills.furina.actions:validate_data',
        energy_max=60,
        constellation_id=8901,
        input_model='gi_simulator.skills.furina.models:FurinaTriggers',
    ))
    register_character(CharacterRegistration.for_character(
        VODYANITSA,
        module='gi_simulator.skills.vodyanitsa.actions',
        definition_loader='gi_simulator.skills.vodyanitsa.actions:DEFINITION',
        hooks_loader='gi_simulator.skills.vodyanitsa.actions:combat_hooks',
        state_model='gi_simulator.skills.vodyanitsa.models:VodyanitsaState',
        report_model='gi_simulator.skills.vodyanitsa.models:VodyanitsaReport',
        validate_data='gi_simulator.skills.vodyanitsa.actions:validate_data',
        energy_max=60,
        constellation_id=14001,
    ))
    register_equipment(EquipmentRegistration(
        kind='weapon',
        key='symphonistofscents',
        identity=13514,
        effect_loader='gi_simulator.equipment.weapons.symphonist_of_scents:SymphonistOfScents',
        metadata=WeaponMetadata('香韵奏者', 'WEAPON_POLE', 'FIGHT_PROP_CRITICAL_HURT', 5),
        passive_validator='gi_simulator.equipment.weapons.symphonist_of_scents:validate_passive',
        summary_builder='gi_simulator.equipment.weapons.symphonist_of_scents:passive_summary',
    ))
    register_equipment(EquipmentRegistration(
        kind='weapon',
        key='azurelight',
        identity=11517,
        effect_loader='gi_simulator.equipment.weapons.azurelight:Azurelight',
        metadata=WeaponMetadata('苍耀', 'WEAPON_SWORD_ONE_HAND', 'FIGHT_PROP_CRITICAL', 5),
        passive_validator='gi_simulator.equipment.weapons.azurelight:validate_passive',
        summary_builder='gi_simulator.equipment.weapons.azurelight:passive_summary',
        state_model='gi_simulator.equipment.models:AzurelightState',
    ))
    register_equipment(EquipmentRegistration(
        kind='weapon',
        key='splendoroftranquilwaters',
        identity=11513,
        effect_loader='gi_simulator.equipment.weapons.splendor:Splendor',
        metadata=WeaponMetadata('静水流涌之辉', 'WEAPON_SWORD_ONE_HAND', 'FIGHT_PROP_CRITICAL_HURT', 5),
        passive_validator='gi_simulator.equipment.weapons.splendor:validate_passive',
        summary_builder='gi_simulator.equipment.weapons.splendor:passive_summary',
        state_model='gi_simulator.equipment.models:SplendorState',
        input_model='gi_simulator.equipment.models:SplendorTriggers',
    ))
    register_equipment(EquipmentRegistration(
        kind='weapon',
        key='favoniussword',
        identity=11401,
        effect_loader='gi_simulator.equipment.weapons.favonius:FavoniusSword',
        metadata=WeaponMetadata('西风剑', 'WEAPON_SWORD_ONE_HAND', 'FIGHT_PROP_CHARGE_EFFICIENCY', 4),
        passive_validator='gi_simulator.equipment.weapons.favonius:validate_passive',
        summary_builder='gi_simulator.equipment.weapons.favonius:passive_summary',
        hit_input_model='gi_simulator.equipment.models:FavoniusInputs',
    ))
    register_equipment(EquipmentRegistration(
        kind='weapon',
        key='thrillingtalesofdragonslayers',
        identity=14302,
        effect_loader='gi_simulator.equipment.weapons.thrilling_tales:ThrillingTales',
        metadata=WeaponMetadata('讨龙英杰谭', 'WEAPON_CATALYST', 'FIGHT_PROP_HP_PERCENT', 3),
        passive_validator='gi_simulator.equipment.weapons.thrilling_tales:validate_passive',
        summary_builder='gi_simulator.equipment.weapons.thrilling_tales:passive_summary',
        state_model='gi_simulator.equipment.models:ThrillingTalesState',
    ))
    register_equipment(EquipmentRegistration(
        kind='artifact',
        key='goldentroupe',
        identity=15032,
        effect_loader='gi_simulator.equipment.artifacts.golden_troupe:GoldenTroupe',
        min_pieces=4,
        artifact_rules={'automatic': ({'pieces': 2,
                        'stats': {'damage_bonus': 20},
                        'damage_types': ['skill']},
                       {'pieces': 4,
                        'stats': {'damage_bonus': 25},
                        'damage_types': ['skill']}),
         'manual': ({'pieces': 4,
                     'stats': {'damage_bonus': 25},
                     'damage_types': ['skill'],
                     'condition': '后台由 off_field 自动判断；登场两秒内由 '
                                  'EquipmentState.golden_troupe.recent_switch 显式表示。'},)},
        state_model='gi_simulator.equipment.models:GoldenTroupeState',
    ))
    register_equipment(EquipmentRegistration(
        kind='artifact',
        key='finaleofthedeepgalleries',
        identity=15040,
        effect_loader='gi_simulator.equipment.artifacts.finale_of_deep_galleries:FinaleOfDeepGalleries',
        passive_validator='gi_simulator.equipment.artifacts.finale_of_deep_galleries:validate_record',
        min_pieces=4,
        artifact_rules={'automatic': ({'pieces': 2,
                        'stats': {'elemental_damage_bonus': {'cryo': 15}},
                        'damage_types': []},),
         'manual': ({'pieces': 4,
                     'stats': {'damage_bonus': 60},
                     'damage_types': ['normal', 'burst'],
                     'condition': '通过 EquipmentState 指定当前能量及两类增伤的六秒禁用状态。'},)},
        state_model='gi_simulator.equipment.models:FinaleState',
    ))
    register_equipment(EquipmentRegistration(
        kind='artifact',
        key='tenacityofthemillelith',
        identity=15017,
        effect_loader='gi_simulator.equipment.artifacts.tenacity:Tenacity',
        passive_validator='gi_simulator.equipment.artifacts.tenacity:validate_record',
        min_pieces=4,
        artifact_rules={'automatic': ({'pieces': 2, 'stats': {'hp_percent': 20}, 'damage_types': []},),
         'manual': ({'pieces': 4,
                     'stats': {'attack_percent': 20, 'shield_strength': 30},
                     'damage_types': [],
                     'condition': '战技命中后触发；调用方确认0.5秒触发资格，3秒到期。'},)},
        hit_input_model='gi_simulator.equipment.models:TenacityInputs',
    ))
    register_equipment(EquipmentRegistration(
        kind='artifact',
        key='scrolloftheheroofcindercity',
        identity=15037,
        effect_loader='gi_simulator.equipment.artifacts.scroll:Scroll',
        passive_validator='gi_simulator.equipment.artifacts.scroll:validate_record',
        min_pieces=2,
        artifact_rules={'automatic': (),
         'manual': ({'pieces': 2,
                     'stats': {},
                     'damage_types': [],
                     'condition': '显式夜魂迸发事件恢复6点能量。'},
                    {'pieces': 4,
                     'stats': {},
                     'damage_types': [],
                     'condition': '显式反应事件产生12%增伤；夜魂加持另有28%，独立到期。'})},
    ))
