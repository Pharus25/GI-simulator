"""Shared helpers for characters with a "月兆祝赐" passive (Ineffa, Flins, Lauma, Columbina, Aino ...).

The passive turns one of the party's reactions into its Lunar variant, makes its owner a Moonsign
member (raising the party's Moonsign level) and often raises the Base DMG of that Lunar reaction
from one of the owner's stats. No concrete character package is imported here.
"""
from functools import lru_cache

from gi_simulator.models.enums import Reaction
from gi_simulator.models.reactions import ReactionContext

LUNAR = frozenset({Reaction.LUNAR_CHARGED, Reaction.LUNAR_BLOOM, Reaction.LUNAR_CRYSTALLIZE})


def capabilities(owner_id, enabled=()):
    """Moonsign membership for ``owner_id`` plus the Lunar variants its passive enables."""
    return [ReactionContext(enabled_variants=set(enabled), moonsign_members={owner_id})]


BENEDICTION = '月兆祝赐'
# 「月兆祝赐」被动中“转为触发……月X反应”所开启的月反应。
VARIANT_PHRASES = {'月感电': Reaction.LUNAR_CHARGED, '月绽放': Reaction.LUNAR_BLOOM, '月结晶': Reaction.LUNAR_CRYSTALLIZE}


@lru_cache(maxsize=None)
def upstream_benediction(key: str):
    """上游天赋中有「月兆祝赐」被动的角色：返回其开启的月反应（可能为空，如只提升月兆的雅珂达）；没有则为 None。"""
    from gi_simulator.data.upstream import read_json
    try:
        talents = read_json(f'ChineseSimplified/talents/{key}.json')
    except FileNotFoundError:
        return None
    for part, record in talents.items():
        if part.startswith('passive') and isinstance(record, dict) and record.get('name', '').startswith(BENEDICTION):
            # 取每个“转为触发”所在的整句，收集其中提到的月反应（哥伦比娅一句开启三种）。
            sentences = [s for s in record.get('description', '').split('。') if '转为触发' in s]
            return frozenset(r for phrase, r in VARIANT_PHRASES.items() for s in sentences
                             if phrase in s[s.index('转为触发'):])
    return None


def upstream_capabilities(party):
    """按队伍成员上游「月兆祝赐」被动推导的月兆身份与月反应（与 gcsim 的 Moonsign 角色一致），不依赖机制是否已实现。"""
    from gi_simulator.extensions.registry import character_registration
    result = []
    for member in party:
        try:
            key = character_registration(member.character.id).key
        except (KeyError, ValueError):
            continue
        enabled = upstream_benediction(key)
        if enabled is not None:
            result.extend(capabilities(member.character.id, enabled))
    return result


def party_capabilities(request):
    """已实现角色声明的能力，加上 ``auto_moonsign`` 开启时按上游数据推导的月兆身份。"""
    from gi_simulator.skills.runtime import collect_party_values
    contexts = list(collect_party_values(request, 'reaction_capabilities'))
    if getattr(request, 'auto_moonsign', True):
        contexts.extend(upstream_capabilities(request.party))
    return contexts


def moonsign_level(request) -> int:
    """队伍月兆等级（0~2，2 为「月兆·满辉」），与按帧战斗相同地由月兆身份推导。

    显式 ``reaction_context`` 为未实现角色注入的月兆身份不在显式动作请求中，这里不计入。
    """
    members, level = set(), 0
    for context in party_capabilities(request):
        members |= context.moonsign_members
        level = max(level, context.moonsign_level)
    return max(level, min(2, len(members)))


def base_bonus(value: float, per: float, rate: float, cap: float) -> float:
    """Base DMG bonus in percentage points: ``rate`` points for each ``per`` of ``value``, at most ``cap``."""
    return min(cap, value / per * rate)
