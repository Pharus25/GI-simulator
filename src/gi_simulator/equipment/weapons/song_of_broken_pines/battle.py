"""松籁响起之时：揭旗之歌全队普攻攻速与限频/冷却/持续时间到期。"""
from gi_simulator.battle.hooks import BattleAdapter
from gi_simulator.battle.watchers import normal_attack_ongoing
from ..builds import resolve_weapon_properties
from .definition import SIGIL_ICD_KEY, COOLDOWN_KEY, SONG_WINDOW_KEY
from .mechanics import expire_in_place


def party_attack_speed(ctx, actor):
    """gcsim 只在普通攻击状态中生效：在该角色上一段普攻动画内开始的下一段普攻（首段不加速）。"""
    if not ctx.equipment_state().song_active or not normal_attack_ongoing(ctx) or ctx.foreground.actor != actor:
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
