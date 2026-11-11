"""Catalog declarations stay discoverable and point to executable implementations."""
from pathlib import Path
import subprocess
import sys

from gi_simulator import list_mechanisms
from gi_simulator.extensions.registry import characters, equipment, resolve


def test_all_builtin_implementations_have_resolvable_unique_rules():
    rules = list_mechanisms()
    assert rules
    assert len({rule.id for rule in rules}) == len(rules)
    expected = {f'character:{key}' for key in characters()} | set(equipment()) | {'artifact:stats'}
    assert {rule.source for rule in rules} == expected
    for rule in rules:
        assert callable(resolve(rule.implementation)), rule.id
        assert all((rule.name, rule.phase, rule.condition, rule.effect))
        assert rule.id.startswith(rule.source + '.')


def test_catalog_filter_is_independent_of_registered_declarations():
    rules = list_mechanisms('furina')
    assert rules == list_mechanisms('character:furina')
    rules[0].name = 'changed locally'
    assert list_mechanisms('furina')[0].name != rules[0].name
    assert list_mechanisms('weapon:not-registered') == []


def test_generated_reference_matches_declarations():
    root = Path(__file__).resolve().parents[1]
    subprocess.run([sys.executable, str(root / 'scripts/generate_mechanism_docs.py'), '--check'],
                   cwd=root, check=True)
