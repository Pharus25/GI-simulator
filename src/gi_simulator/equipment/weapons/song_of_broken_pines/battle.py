"""松籁响起之时：揭旗之歌全队普攻攻速与限频/冷却/持续时间到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from ..builds import resolve_weapon_properties
from .definition import SIGIL_ICD_KEY, COOLDOWN_KEY, SONG_WINDOW_KEY
from .mechanics import expire_in_place


def party_attack_speed(ctx, actor):
    if not ctx.equipment_state().song_active:
        return 0.0
    _, _, _, (_, speed_percent, _) = resolve_weapon_properties(ctx.member.weapon)
    return speed_percent / 100.0


def expire_state(ctx, key, target):
    if key not in (SIGIL_ICD_KEY, COOLDOWN_KEY, SONG_WINDOW_KEY):
        return False
    expire_in_place(ctx.equipment_state(), key)
    return True


def battle_adapter():
    return BattleAdapter(party_attack_speed=party_attack_speed, expire_state=expire_state)
