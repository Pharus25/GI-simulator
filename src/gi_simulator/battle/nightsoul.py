"""Automatic Nightsoul Burst: a party-wide trigger, independent of any one character's rules.

When the party has Natlan members, a party member's elemental (non-physical) damage triggers
Nightsoul Burst; the cooldown depends on the number of Natlan members (gcsim:
1/2/3+ members -> 18/12/9 s). Listeners receive the existing NightsoulBurstEvent.
"""
from gi_simulator.catalog.travelers import record_key
from gi_simulator.models.events import NightsoulBurstEvent

COOLDOWN_SECONDS = {1: 18, 2: 12, 3: 9}
ELEMENTS = frozenset(('pyro', 'hydro', 'electro', 'cryo', 'dendro', 'anemo', 'geo'))
NATLAN = 'ASSOC_NATLAN'
GATE = (None, 'nightsoul_burst')


def natlan_members(party):
    """Count members whose upstream record belongs to Natlan (read once per battle)."""
    from gi_simulator.data.upstream import read_json
    from gi_simulator.extensions.registry import character_registration
    count = 0
    for member in party:
        key = record_key(character_registration(member.character.id).key)
        try:
            record = read_json(f'ChineseSimplified/characters/{key}.json', keys=('associationType',))
        except FileNotFoundError:
            continue  # 无上游记录的扩展角色不计为纳塔角色
        count += record == NATLAN
    return count


class NightsoulBurst:
    def __init__(self, battle):
        self.battle = battle
        count = natlan_members(battle.world.party) if battle.config.auto_nightsoul_burst else 0
        self.cooldown = COOLDOWN_SECONDS[min(count, 3)] * 60 if count else None
        if self.cooldown:
            battle.assume(f'Nightsoul Burst triggers on party elemental damage ({count} Natlan member(s), '
                          f'{self.cooldown // 60}s cooldown).')

    def observe(self, owner, element):
        b = self.battle
        if self.cooldown is None or element not in ELEMENTS or not b.ready(*GATE):
            return
        b.gate(*GATE, self.cooldown)
        b.log('nightsoul_burst', owner, element=element, ready_frame=b.frame + self.cooldown)
        # Dispatch after the current damage settles, on the same frame.
        b.schedule(b.frame, lambda: b.external(NightsoulBurstEvent(source_id=owner), assumed=False))
