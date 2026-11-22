"""Scaffold a character, weapon or artifact-set package from local genshin-db data.

    python scripts/new_extension.py character mona [--stateful] [--battle] [--register]
    python scripts/new_extension.py weapon favoniussword --package favonius [--stateful] [--battle] [--register]
    python scripts/new_extension.py artifact gladiatorsfinale --package gladiators_finale --min-pieces 4 [--register]

Everything that can be read from upstream data is pre-filled (identity, metadata, a draft of the
damage components, energy, talent upgrades, description checks). Game rules are left as
``NotImplementedError`` so a registered but unfinished package fails loudly instead of looking
supported. ``--register`` also edits ``extensions/builtins.py`` (and ``catalog/characters.py``);
without it the registration snippet is printed. Use ``--dry-run`` to preview without writing.
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'src' / 'gi_simulator'
DOT = 'gi_simulator'


def data_root() -> Path:
    override = os.environ.get('GI_SIMULATOR_ASSETS')
    return (Path(override).expanduser().resolve() if override else ROOT / 'assets') / 'genshindb'


def read(relative: str) -> dict:
    path = data_root() / relative
    if not path.is_file():
        raise SystemExit(f'Missing {path}; check the key or run python scripts/update_game_data.py --skip-enka')
    return json.loads(path.read_text(encoding='utf-8'))


def camel(name: str) -> str:
    return ''.join(part[:1].upper() + part[1:] for part in name.split('_') if part)


def literal(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def python_tuple(values) -> str:
    inner = ', '.join(literal(v) for v in values)
    return f'({inner},)' if len(values) == 1 else f'({inner})'


# --------------------------------------------------------------------------- characters

ELEMENTS = {'ELEMENT_PYRO': 'pyro', 'ELEMENT_HYDRO': 'hydro', 'ELEMENT_ANEMO': 'anemo', 'ELEMENT_ELECTRO': 'electro',
            'ELEMENT_DENDRO': 'dendro', 'ELEMENT_CRYO': 'cryo', 'ELEMENT_GEO': 'geo'}
ORDINALS = '一二三四五六七八'
SCALING = (('生命值上限', 'hp'), ('最大生命值', 'hp'), ('生命值', 'hp'), ('防御力', 'defense'),
           ('元素精通', 'elemental_mastery'), ('攻击力', 'attack'))
NOT_DAMAGE = ('提升', '加成', '降低', '减免', '吸收', '治疗', '护盾', '持续', '冷却', '消耗', '能量', '间隔', '恢复')
PLACEHOLDER = re.compile(r'\{(param\d+):([^}]*)\}')


def scaling_for(tail: str) -> str:
    for word, stat in SCALING:
        if word in tail:
            return stat
    return 'attack'


def draft_components(talents, element, weapon_type):
    """Damage components inferred from talent labels: (component key, args, comment)."""
    components, used, normal_counts = [], set(), {}
    for combat, prefix in (('combat1', 'normal'), ('combat2', 'skill'), ('combat3', 'burst')):
        record = talents.get(combat) or {}
        for label in record.get('attributes', {}).get('labels', ()):
            title, _, value = label.partition('|')
            if '伤害' not in title or any(word in title for word in NOT_DAMAGE):
                continue
            matches = [m for m in PLACEHOLDER.finditer(value) if 'P' in m.group(2)]  # Multipliers are percentages.
            if not matches:
                continue
            if combat == 'combat1':
                damage_type = 'charged' if ('重击' in title or '瞄准' in title) else \
                    'plunge' if ('下坠' in title or '坠地' in title) else 'normal'
                hit_element = element if weapon_type == 'WEAPON_CATALYST' else 'none'
            else:
                damage_type, hit_element = ('skill' if combat == 'combat2' else 'burst'), element
            ordinal = re.match(rf'([{ORDINALS}])段伤害', title)
            for index, match in enumerate(matches):
                tail = value[match.end():].split('+', 1)[0].split('/', 1)[0]
                if ordinal:
                    number = ORDINALS.index(ordinal.group(1)) + 1
                    normal_counts[number] = len(matches)
                    name = f'normal_attack_{number}' + (f'_hit_{index + 1}' if len(matches) > 1 else '')
                elif damage_type == 'charged' and len(matches) == 1:
                    name = 'charged_attack'
                elif title.startswith('下坠期间'):
                    name = 'plunge_collision'
                elif '低空/高空' in title and len(matches) == 2:
                    name = ('low_plunge', 'high_plunge')[index]
                else:
                    name = f'{prefix}_{match.group(1)}'
                while name in used:
                    name += '_'
                used.add(name)
                comment = f"{record.get('name', combat)} · {title}" + (f' [{match.group(1)}]' if len(matches) > 1 else '')
                if combat == 'combat1' and damage_type == 'charged' and weapon_type == 'WEAPON_BOW':
                    comment += '；弓箭满蓄力瞄准为元素伤害，请核对元素'
                if re.search(r'月(感电|绽放|结晶)|星(扩散|超导)', title):
                    comment += '；月/星反应伤害：需设置 reaction_damage，见 docs/reactions.md'
                components.append((name, (combat, match.group(1), hit_element, scaling_for(tail), damage_type), comment))
    return components, normal_counts


def energy_cost(key, talents):
    for label in (talents.get('combat3') or {}).get('attributes', {}).get('labels', ()):
        title, _, value = label.partition('|')
        match = PLACEHOLDER.search(value)
        if '元素能量' in title and match:
            values = read('stats/talents.json').get(key, {}).get('combat3', {}).get(match.group(1))
            if values:
                return values[0]
    return None


def talent_upgrades(talents, constellations):
    burst_name = (talents.get('combat3') or {}).get('name')
    if burst_name and burst_name in constellations.get('c3', {}).get('description', ''):
        return {'combat3': 3, 'combat2': 5}
    return {'combat2': 3, 'combat3': 5}


def character_files(key, args):
    record = read(f'ChineseSimplified/characters/{key}.json')
    talents = read(f'ChineseSimplified/talents/{key}.json')
    constellations = read(f'ChineseSimplified/constellations/{key}.json')
    identity, name, weapon_type = record['id'], record['name'], record['weaponType']
    element = ELEMENTS.get(record.get('elementType'), 'none')
    constant = key.upper()
    components, normal_counts = draft_components(talents, element, weapon_type)
    energy = energy_cost(key, talents)
    upgrades = talent_upgrades(talents, constellations)
    pkg = f'{DOT}.skills.{args.package}'
    state = f'{camel(args.package)}State'
    normal_count = max(normal_counts) if normal_counts else 4
    names = {c: (talents.get(c) or {}).get('name') for c in ('combat1', 'combat2', 'combat3') if talents.get(c)}

    component_lines = '\n'.join(
        f"    {literal(n)}: DamageComponent({', '.join(literal(a) for a in values)}),  # {c}"
        for n, values, c in components) or '    # TODO: 未能从天赋文字识别伤害分量，请手工声明'
    definition = f'''"""{name}：身份、语义参数与机制索引；导入时不读取资源。"""
from gi_simulator.skills.definitions import CharacterDefinition, DamageComponent
from gi_simulator.catalog.characters import {constant}

CHARACTER_ID = {constant}.character_id

# 由 scripts/new_extension.py 根据天赋文字草拟：参数位置、倍率属性和伤害类型需逐项核对，
# 并按实际机制重命名、拆分或删除；非伤害参数（治疗、持续时间等）放入 extra_parameters。
DEFINITION = CharacterDefinition.for_character({constant}, {{
{component_lines}
}}, talent_upgrades={literal(upgrades)}, extra_parameters={{
    # 'burst_heal_percent': ('combat3', 'param2'),
}})

# 日志与 Buff 使用的上游中文名称写成常量，并在 validation.py 中核对。
TALENT_NAMES = {literal(names)}
# 用到命座名称时按 {{'c1': '...'}} 填写。
CONSTELLATION_NAMES = {{}}
# 日志与 Buff 中出现的描述用语（效果名、状态名）：用语 -> (kind, part)，校验其仍出现在对应描述中。
TERMS = {{}}

# TODO: 每条机制一项（id / name / phase / condition / effect / implementation），实现后再填写。
MECHANISMS = ()
'''
    actions = [f'"""{name}：单段伤害与完整施放的动作入口。"""',
               'from gi_simulator.models.constellations import LevelMode',
               'from gi_simulator.models.actions import SkillAction',
               'from gi_simulator.models.skill import Skill',
               'from .definition import DEFINITION', '']
    for component, _, comment in components:
        actions += ['', f"def {component}(*, level: int | None = None, level_mode: LevelMode = 'base') -> Skill:",
                    f'    {literal(comment)}', f'    return DEFINITION.damage({literal(component)}, level, level_mode)', '']
    for action in ('skill', 'burst'):
        actions += ['', f"def cast_{action}(*, level: int = 10, level_mode: LevelMode = 'base') -> SkillAction:",
                    f'    return DEFINITION.action({literal(action)}, level, level_mode)', '']
    groups, special = {}, []
    for component, values, _ in components:
        if values[0] != 'combat1':
            continue
        action = re.sub(r'_hit_\d+$', '', component)
        if re.fullmatch(r'normal_attack_\d+|charged_attack|plunge_collision|low_plunge|high_plunge', action):
            groups.setdefault(action, []).append(component)
        else:
            special.append(component)  # Non-standard attacks need their own trigger rules.
    imports = sorted({c for members in groups.values() for c in members})
    basic = '\n'.join(f'    {literal(a)}: ({", ".join(m)},),' for a, m in groups.items())
    import_line = f"from .actions import {', '.join(imports)}\n" if imports else ''
    special_note = (f"# TODO: 普攻天赋中的特殊攻击 {', '.join(special)} 需要自己的触发规则，未放入 BASIC_ATTACKS。\n"
                    if special else '')
    mechanics = f'''"""{name}：动作效果与规则。"""
from gi_simulator.models.actions import ActionEffects, ActionRequest
from .definition import CHARACTER_ID, DEFINITION
{import_line}
# 草拟：普攻、重击、下落只结算伤害。若普攻有特殊规则（附魔、资源、形态），在这里改写。
BASIC_ATTACKS = {{
{basic}
}}
{special_note}


def build_effects(request: ActionRequest) -> ActionEffects:
    caster = request.party[request.caster_index].character
    if caster.id != CHARACTER_ID or request.action.character_id != CHARACTER_ID:
        raise ValueError('{key} actions require {key} as caster')
    key = request.action.key
    if key in BASIC_ATTACKS:
        level = DEFINITION.action_level(request, 'combat1')
        return ActionEffects(damages=[factory(level=level, level_mode='final') for factory in BASIC_ATTACKS[key]])
    if key in ('skill', 'burst'):
        raise NotImplementedError(f'TODO: implement {key}.{{key}}')
    raise ValueError(f'Unsupported {key} action: {{key}}')
'''
    hooks = '''"""引擎阶段委托给命名规则；只填写需要的回调。"""


def combat_hooks():
    from gi_simulator.skills.hooks import CharacterHooks
    return CharacterHooks()  # TODO: prepare_action / before_hit / after_hit / buffs ...
'''
    validation = f'''"""固定上游数据的参数与名称校验，调用时才读取资源。"""
from gi_simulator.data.upstream import validate_character_names
from .definition import DEFINITION, TALENT_NAMES, CONSTELLATION_NAMES, TERMS


def validate_data(directory) -> None:
    DEFINITION.validate_components(directory)
    validate_character_names({literal(key)}, directory, talents=TALENT_NAMES,
                             constellations=CONSTELLATION_NAMES, terms=TERMS)
    raise NotImplementedError('TODO: validate the remaining parameters and rule assumptions, then remove this line')
'''
    files = {'__init__.py': f'"""{name}（{key}）的战斗机制。"""\n', 'definition.py': definition,
             'actions.py': '\n'.join(actions).rstrip() + '\n', 'mechanics.py': mechanics,
             'hooks.py': hooks, 'validation.py': validation}
    if args.stateful:
        files['models.py'] = f'''"""{name} 的持久状态与显式输入。"""
from typing import ClassVar
from pydantic import Field
from gi_simulator.catalog.characters import CharacterIdentity, {constant}
from gi_simulator.catalog.references import CharacterId
from gi_simulator.models.character_state import OwnedCharacterState


class {state}(OwnedCharacterState):
    owner: ClassVar[CharacterIdentity] = {constant}
    source_id: CharacterId = {constant}.character_id
    # TODO: 层数/次数使用明确边界，例如 stacks: int = Field(default=0, strict=True, ge=0, le=3)
'''
    if args.battle:
        files['battle.py'] = f'''"""{name} 的时间相关特例；伤害规则留在 mechanics。"""
from gi_simulator.battle.hooks import BattleAdapter


def battle_adapter():
    return BattleAdapter(normal_count={normal_count})  # 能量上限由注册信息提供
'''
    registration = ['    register_character(CharacterRegistration.for_character(',
                    f'        {constant},',
                    f"        action_loader='{pkg}.mechanics:build_effects',",
                    f"        definition_loader='{pkg}.definition:DEFINITION',",
                    f"        hooks_loader='{pkg}.hooks:combat_hooks',",
                    f"        validate_data='{pkg}.validation:validate_data',",
                    f"        mechanisms_loader='{pkg}.definition:MECHANISMS',",
                    f"        constellation_id={constellations['id']},",
                    f"        energy_max={energy if energy is not None else 'None,  # TODO'}" + (',' if energy is not None else '')]
    if args.stateful:
        registration.append(f"        state_model='{pkg}.models:{state}',")
    if args.battle:
        registration.append(f"        battle_adapter_loader='{pkg}.battle:battle_adapter',")
    registration.append('    ))')
    notes = [f'{name}：{len(components)} 个伤害分量草稿，普攻 {normal_count} 段，'
             f'爆发能量 {energy if energy is not None else "未识别"}，命座加级 {upgrades}']
    if args.battle:
        keys = [*[f'normal_attack_{n}' for n in range(1, normal_count + 1)], 'charged_attack',
                'plunge_collision', 'low_plunge', 'high_plunge', 'skill', 'burst']
        notes.append('按帧战斗还需在 data/battle_timings.json 补充：' + ', '.join(f'{key}.{a}' for a in keys))
    return PACKAGE / 'skills' / args.package, files, '\n'.join(registration), \
        dict(constant=constant, key=key, identity=identity), notes


# --------------------------------------------------------------------------- equipment

def value_template(descriptions, values):
    """Description template with ``{values[i]}`` slots that reproduces every refinement, or None."""
    first = descriptions[0]
    template, position = '', 0
    for index, value in enumerate(values[0]):
        found = first.find(value, position)
        if found < 0:
            return None
        template += first[position:found].replace('{', '{{').replace('}', '}}') + f'{{values[{index}]}}'
        position = found + len(value)
    template += first[position:].replace('{', '{{').replace('}', '}}')
    try:
        if all(template.format(values=v) == d for d, v in zip(descriptions, values)):
            return template
    except (IndexError, KeyError, ValueError):
        pass
    return None


def battle_stub(name):
    return f'''"""{name} 的冷却、随机与到期；规则留在 mechanics。"""
from gi_simulator.battle.hooks import BattleAdapter


def battle_adapter():
    return BattleAdapter()  # TODO: prepare_hit / roll_hit / state_event / expire_state ...
'''


def state_stub(title, state):
    return f'''"""{title} 的装备状态与显式输入。"""
from pydantic import Field
from gi_simulator.models.base import StrictModel


class {state}(StrictModel):
    pass  # TODO: 层数/窗口字段，例如 stacks: int = Field(default=0, strict=True, ge=0, le=3)
'''


def weapon_files(key, args):
    meta = read(f'ChineseSimplified/weapons/{key}.json')
    ranks = [meta[f'r{r}'] for r in range(1, 6)]
    values = [r['values'] for r in ranks]
    template = value_template([r['description'] for r in ranks], values)
    count = len(values[0])
    pkg = f'{DOT}.equipment.weapons.{args.package}'
    cls = args.class_name or camel(args.package)
    semantics = python_tuple([f'value_{i + 1}' for i in range(count)]) if count else '()'
    definition = f'''"""{meta['name']}：身份、参数语义与机制索引。"""
SOURCE = 'weapon:{key}'
KEY = '{key}'
IDENTITY = {meta['id']}

# 上游 r1～r5 values 的顺序；把占位名改成有意义的语义名（同时更新 passive_summary）。
# r1：{' / '.join(values[0])}
PARAMETER_SEMANTICS = {semantics}


def passive_summary(ranks):
    return dict(zip(PARAMETER_SEMANTICS, ranks))


# TODO: 每条机制一项（id / name / phase / condition / effect / implementation），实现后再填写。
MECHANISMS = ()
'''
    check = (f'    check_description(entry, {literal(template)}.format(values=values))'
             if template is not None else
             "    raise NotImplementedError('TODO: description has no simple template; check it by hand')")
    validation = f'''"""Checks against the upstream equipment record (generated from r1～r5)."""
from ..validation import check_description

# r1 描述：{ranks[0]['description'].replace(chr(10), chr(10) + '# ')}


def _number(value):
    return float(value[:-1]) if value.endswith('%') else float(value)


def validate_passive(entry, rank):
    values = entry['values']
    if not isinstance(values, list) or len(values) != {count}:
        raise ValueError('Weapon refinement parameters changed')
{check}
    return [_number(value) for value in values]  # 百分比以百分点返回，例如 '60%' -> 60.0
'''
    mechanics = f'''"""{meta['name']}：被动规则与引擎阶段编排。"""
from ..builds import resolve_weapon_properties
from ...types import EquipmentEffect, EquipmentEffects
from .definition import SOURCE


class {cls}(EquipmentEffect):
    """只实现需要的阶段：collect_buffs 是只读查询，触发与层数放在事件阶段。"""

    def collect_buffs(self, context):
        params = resolve_weapon_properties(context.weapon)[3]
        raise NotImplementedError(f'TODO: implement {{SOURCE}} passive with {{params}}')
'''
    files = {'__init__.py': f'"""{meta["name"]}（{key}）的被动机制。"""\n', 'definition.py': definition,
             'validation.py': validation, 'mechanics.py': mechanics}
    state = f'{cls}State'
    if args.stateful:
        files['models.py'] = state_stub(meta['name'], state)
    if args.battle:
        files['battle.py'] = battle_stub(meta['name'])
    registration = [
        '    register_equipment(EquipmentRegistration(',
        f"        kind='weapon', key='{key}', identity={meta['id']},",
        f"        metadata=WeaponMetadata({literal(meta['name'])}, '{meta['weaponType']}', "
        f"'{meta['mainStatType']}', {meta['rarity']}),",
        f"        effect_loader='{pkg}.mechanics:{cls}',",
        f"        passive_validator='{pkg}.validation:validate_passive',",
        f"        summary_builder='{pkg}.definition:passive_summary',",
        f"        mechanisms_loader='{pkg}.definition:MECHANISMS',"]
    if args.stateful:
        registration.append(f"        state_model='{pkg}.models:{state}',")
    if args.battle:
        registration.append(f"        battle_adapter_loader='{pkg}.battle:battle_adapter',")
    registration.append('    ))')
    notes = [f"{meta['name']}：{count} 个精炼参数，描述模板{'已生成' if template else '需手工核对'}"]
    return PACKAGE / 'equipment' / 'weapons' / args.package, files, '\n'.join(registration), None, notes


def artifact_files(key, args):
    data = read(f'ChineseSimplified/artifacts/{key}.json')
    pkg = f'{DOT}.equipment.artifacts.{args.package}'
    cls = args.class_name or camel(args.package)
    definition = f'''"""{data['name']}：身份、件数规则与机制索引。"""
SOURCE = 'artifact:{key}'
KEY = '{key}'
IDENTITY = {data['id']}

EFFECT_2PC = {literal(data['effect2Pc'])}
EFFECT_4PC = {literal(data['effect4Pc'])}

# automatic：满足件数即常驻，例如 {{'pieces': 2, 'stats': {{'damage_bonus': 15}}, 'damage_types': []}}；
# manual：动态效果的说明（含 condition），实际触发由 mechanics 实现。
ARTIFACT_RULES = {{
    'automatic': (),  # TODO
    'manual': (),  # TODO
}}

# TODO: 常驻项用 static_2pc / static_4pc，动态规则各一项。
MECHANISMS = ()
'''
    validation = '''"""Checks against the upstream equipment record."""
from .definition import EFFECT_2PC, EFFECT_4PC

ARTIFACT_RULES_READY = False  # 填完 ARTIFACT_RULES / MECHANISMS 并实现 mechanics 后改为 True


def validate_record(data):
    if (data['effect2Pc'], data['effect4Pc']) != (EFFECT_2PC, EFFECT_4PC):
        raise ValueError('Artifact description changed; review calculation rules')
    if not ARTIFACT_RULES_READY:
        raise NotImplementedError('TODO: fill ARTIFACT_RULES / MECHANISMS, then set ARTIFACT_RULES_READY = True')
'''
    mechanics = f'''"""{data['name']}：动态套装效果与引擎阶段编排。"""
from ...types import EquipmentEffect, EquipmentEffects
from .definition import SOURCE


class {cls}(EquipmentEffect):
    """常驻属性由 ARTIFACT_RULES['automatic'] 自动收集，这里只实现动态效果。"""

    def collect_buffs(self, context):
        raise NotImplementedError(f'TODO: implement {{SOURCE}} dynamic effects')
'''
    files = {'__init__.py': f'"""{data["name"]}（{key}）的套装机制。"""\n', 'definition.py': definition,
             'validation.py': validation, 'mechanics.py': mechanics}
    state = f'{cls}State'
    if args.stateful:
        files['models.py'] = state_stub(data['name'], state)
    if args.battle:
        files['battle.py'] = battle_stub(data['name'])
    registration = [
        '    register_equipment(EquipmentRegistration(',
        f"        kind='artifact', key='{key}', identity={data['id']},",
        f'        min_pieces={args.min_pieces},',
        f"        effect_loader='{pkg}.mechanics:{cls}',",
        f"        artifact_rules_loader='{pkg}.definition:ARTIFACT_RULES',",
        f"        passive_validator='{pkg}.validation:validate_record',",
        f"        mechanisms_loader='{pkg}.definition:MECHANISMS',"]
    if args.stateful:
        registration.append(f"        state_model='{pkg}.models:{state}',")
    if args.battle:
        registration.append(f"        battle_adapter_loader='{pkg}.battle:battle_adapter',")
    registration.append('    ))')
    return PACKAGE / 'equipment' / 'artifacts' / args.package, files, '\n'.join(registration), None, \
        [f"{data['name']}：两件套/四件套描述已写入校验"]


# --------------------------------------------------------------------------- output

def test_file(kind, key):
    lines = [f'"""{kind} {key}: acceptance tests (generated skeleton)."""', 'import pytest', '']
    if kind == 'character':
        lines += ['from gi_simulator.extensions.registry import character_registration, resolve', '', '',
                  'def test_registration_and_upstream_data():',
                  f"    registration = character_registration('{key}')",
                  '    resolve(registration.validate_data)(None)', '']
    else:
        lines += ['from gi_simulator.extensions.registry import equipment_registration', '', '',
                  'def test_registration_and_upstream_data():',
                  f"    registration = equipment_registration('{kind}:{key}')",
                  f"    assert registration.key == '{key}'"]
        if kind == 'weapon':
            lines += ['    from gi_simulator import load_weapon',
                      '    for refinement in range(1, 6):',
                      f"        load_weapon('{key}', refinement=refinement)"]
        else:
            lines += ['    from gi_simulator.data.artifacts import read_artifact_set',
                      f"    read_artifact_set('{key}')"]
        lines.append('')
    lines += ['', "@pytest.mark.skip(reason='TODO: 按 EXTENDING.md 第 10 节补充机制验收用例')",
              'def test_mechanics():', '    raise NotImplementedError', '']
    return ROOT / 'tests' / f'test_{key}.py', '\n'.join(lines)


def register(snippet, identity, dry_run):
    builtins = PACKAGE / 'extensions' / 'builtins.py'
    text = builtins.read_text(encoding='utf-8')
    if snippet.splitlines()[1].strip() in text:
        raise SystemExit('Registration already exists in extensions/builtins.py')
    if identity is not None:
        catalog = PACKAGE / 'catalog' / 'characters.py'
        source = catalog.read_text(encoding='utf-8')
        constant, key, number = identity['constant'], identity['key'], identity['identity']
        if f"CharacterIdentity('{key}'" not in source:
            anchor = re.search(r'^BUILTIN_CHARACTERS = MappingProxyType\(\{c\.key: c for c in \((.*)\)\}\)$',
                               source, re.M)
            if anchor is None:
                raise SystemExit('Cannot find BUILTIN_CHARACTERS in catalog/characters.py; edit it by hand')
            source = (source[:anchor.start()] + f"{constant} = CharacterIdentity('{key}', {number})\n"
                      + f'BUILTIN_CHARACTERS = MappingProxyType({{c.key: c for c in ({anchor.group(1)}, {constant})}})'
                      + source[anchor.end():])
            if not dry_run:
                catalog.write_text(source, encoding='utf-8')
            print(f'{"would edit" if dry_run else "edit"} catalog/characters.py: + {constant}')
        imports = re.search(r'^from gi_simulator\.catalog\.characters import (.*)$', text, re.M)
        if imports is None:
            raise SystemExit('Cannot find the character import in extensions/builtins.py; edit it by hand')
        if constant not in [name.strip() for name in imports.group(1).split(',')]:
            text = text[:imports.end(1)] + f', {constant}' + text[imports.end(1):]
    text = text.rstrip('\n') + '\n' + snippet + '\n'
    if not dry_run:
        builtins.write_text(text, encoding='utf-8')
    print(f'{"would edit" if dry_run else "edit"} extensions/builtins.py: + registration')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('kind', choices=('character', 'weapon', 'artifact'))
    parser.add_argument('key', help='canonical upstream English key, e.g. favoniussword')
    parser.add_argument('--package', help='Python package name (default: the key)')
    parser.add_argument('--class-name', help='EquipmentEffect class name (equipment only)')
    parser.add_argument('--min-pieces', type=int, default=4, help='artifact dynamic-effect threshold')
    parser.add_argument('--stateful', action='store_true', help='also create models.py')
    parser.add_argument('--battle', action='store_true', help='also create battle.py')
    parser.add_argument('--register', action='store_true', help='edit builtins.py (and the character catalog)')
    parser.add_argument('--dry-run', action='store_true', help='print what would be written')
    args = parser.parse_args(argv)
    args.key = args.key.strip().casefold()
    args.package = args.package or args.key
    if not re.fullmatch(r'[a-z][a-z0-9_]*', args.package):
        raise SystemExit('Package names must be lower-case identifiers')
    parent = {'character': PACKAGE / 'skills', 'weapon': PACKAGE / 'equipment' / 'weapons',
              'artifact': PACKAGE / 'equipment' / 'artifacts'}[args.kind]
    if (parent / args.package).exists():
        raise SystemExit(f'{(parent / args.package).relative_to(ROOT)} already exists; '
                         'choose another --package or remove it')
    builder = {'character': character_files, 'weapon': weapon_files, 'artifact': artifact_files}[args.kind]
    folder, files, snippet, identity, notes = builder(args.key, args)
    test_path, test_source = test_file(args.kind, args.key)
    verb = 'would write' if args.dry_run else 'write'
    for name, content in files.items():
        print(f'{verb} {(folder / name).relative_to(ROOT)}')
        if args.dry_run:
            print('    ' + content.rstrip().replace('\n', '\n    '))
    if not test_path.exists():
        print(f'{verb} {test_path.relative_to(ROOT)}')
    if not args.dry_run:
        folder.mkdir(parents=True)
        for name, content in files.items():
            (folder / name).write_text(content, encoding='utf-8')
        if not test_path.exists():
            test_path.write_text(test_source, encoding='utf-8')
    if args.register:
        register(snippet, identity, args.dry_run)
    else:
        print('\nAdd to extensions/builtins.py::install() when ready (or rerun with --register):\n' + snippet)
        if identity is not None:
            print(f"\nand to catalog/characters.py: {identity['constant']} = CharacterIdentity("
                  f"'{identity['key']}', {identity['identity']}), plus BUILTIN_CHARACTERS")
    print('\n' + '\n'.join(notes))
    print('Next: implement the TODOs (see EXTENDING.md), then run python -m pytest -q')


if __name__ == '__main__':
    main()
