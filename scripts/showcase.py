"""Display an Enka showcase with Redis caching: python -m scripts.showcase."""
import enka
import asyncio
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

# 自定义缓存，将 TTL 延长至 1 小时 (3600 秒)
class LongTTLRedisCache(enka.cache.RedisCache):
    async def set(self, key: str, value: str, ttl: int) -> None:
        # 忽略传入的 ttl (通常是 60s)，强制设为 3600s
        await super().set(key, value, 3600)

UID = 300000001
# UID = 516770710
cache = LongTTLRedisCache()

async def main():
    async with enka.GenshinClient(timeout=30, lang="zh-cn", cache=cache) as client:
        await client.update_assets()
        showcase = await client.fetch_showcase(UID)
        return showcase

def display_character_showcase(character):
    console = Console()

    # --- 1. 角色与武器基础信息装饰 ---
    weapon = character.weapon
    cons_count = len([c for c in character.constellations if c.unlocked])
    header_text = Text.assemble(
        (f" {character.name} ", "bold white on cyan"),
        (f" LV.{character.level} ", "bold cyan"),
        (f" 命之座: {cons_count} ", "bold yellow"),
        (f" | {weapon.name} (精{weapon.refinement}) LV.{weapon.level}", "italic cyan")
    )
    console.print(Panel(header_text, border_style="cyan", expand=False))

    # --- 2. 最终面板属性表格 (横向精简) ---
    stats = character.stats
    
    # 动态匹配元素伤害加成
    from enka.enums.gi import FightPropType
    
    def get_stat_val(prop: FightPropType):
        stat = stats.get(prop)
        return stat.value if stat else 0.0

    element_bonus_map = {
        "火": get_stat_val(FightPropType.FIGHT_PROP_FIRE_ADD_HURT),
        "水": get_stat_val(FightPropType.FIGHT_PROP_WATER_ADD_HURT),
        "风": get_stat_val(FightPropType.FIGHT_PROP_WIND_ADD_HURT),
        "雷": get_stat_val(FightPropType.FIGHT_PROP_ELEC_ADD_HURT),
        "草": get_stat_val(FightPropType.FIGHT_PROP_GRASS_ADD_HURT),
        "冰": get_stat_val(FightPropType.FIGHT_PROP_ICE_ADD_HURT),
        "岩": get_stat_val(FightPropType.FIGHT_PROP_ROCK_ADD_HURT),
        "物理": get_stat_val(FightPropType.FIGHT_PROP_PHYSICAL_ADD_HURT)
    }

    element_color_map = {
        "火": "bold red",
        "水": "bold blue",
        "风": "bold green",
        "雷": "bold magenta",
        "草": "bold bright_green",
        "冰": "bold cyan",
        "岩": "bold yellow",
        "物理": "bold white"
    }

    # 找到最高的元素加成
    bonus_name, bonus_val = max(element_bonus_map.items(), key=lambda x: x[1])
    if bonus_val > 0:
        color = element_color_map.get(bonus_name, "white")
        bonus_str = f"[{color}]{bonus_name} +{bonus_val * 100:.1f}%[/]"
    else:
        bonus_str = "无加成"
    
    stats_table = Table(show_header=True, header_style="bold magenta", box=None, padding=(0, 1))
    stats_table.add_column("生命值", justify="center")
    stats_table.add_column("攻击力", justify="center")
    stats_table.add_column("防御力", justify="center")
    stats_table.add_column("精通", justify="center")
    stats_table.add_column("双暴 (CR/CD)", justify="center")
    stats_table.add_column("充能", justify="center")
    stats_table.add_column("元素加成", justify="center")

    # 格式化数值
    cr = f"{get_stat_val(FightPropType.FIGHT_PROP_CRITICAL) * 100:.1f}%"
    cd = f"{get_stat_val(FightPropType.FIGHT_PROP_CRITICAL_HURT) * 100:.1f}%"
    er = f"{get_stat_val(FightPropType.FIGHT_PROP_CHARGE_EFFICIENCY) * 100:.1f}%"
    
    stats_table.add_row(
        f"{int(get_stat_val(FightPropType.FIGHT_PROP_MAX_HP))}",
        f"{int(get_stat_val(FightPropType.FIGHT_PROP_CUR_ATTACK))}",
        f"{int(get_stat_val(FightPropType.FIGHT_PROP_CUR_DEFENSE))}",
        f"{int(get_stat_val(FightPropType.FIGHT_PROP_ELEMENT_MASTERY))}",
        f"[bold red]{cr} / {cd}[/]",
        f"{er}",
        f"{bonus_str}"
    )
    console.print(stats_table)

    # --- 3. 圣遗物细节表格 ---
    table = Table(show_header=True, header_style="bold blue", border_style="dim")
    table.add_column("部位", style="dim", width=8, justify="center")
    table.add_column("圣遗物 (套装)", width=25)
    table.add_column("主词条", justify="right", style="bold green")
    table.add_column("副词条", style="yellow")
    table.add_column("CV", justify="right", style="bold red")

    equip_map = {
        "EQUIP_BRACER": "生之花",
        "EQUIP_NECKLACE": "死之羽",
        "EQUIP_SHOES": "时之沙",
        "EQUIP_RING": "空之杯",
        "EQUIP_DRESS": "理之冠"
    }

    for art in character.artifacts:
        part_name = equip_map.get(art.equip_type.value)
        name_and_set = f"{art.name}\n[dim]{art.set_name}[/dim]"
        main_stat_str = f"{art.main_stat.name}\n+{art.main_stat.formatted_value}"
        
        sub_stat_lines = []
        cv = 0.0
        for sub in art.sub_stats:
            sub_stat_lines.append(f"{sub.name} +{sub.formatted_value}")
            if "暴击率" in sub.name: cv += sub.value * 2
            elif "暴击伤害" in sub.name: cv += sub.value

        cv_str = f"{cv:.1f}"
        if cv >= 40: cv_str = f"[blink bold yellow]🔥 {cv_str}[/]"

        table.add_row(part_name, name_and_set, main_stat_str, "\n".join(sub_stat_lines), cv_str)
        table.add_section()

    console.print(table)

if __name__ == '__main__':
    showcase = asyncio.run(main())
    for i, char in enumerate(showcase.characters):
        display_character_showcase(char)
        if i < len(showcase.characters) - 1:
            Console().rule(style="dim cyan")
