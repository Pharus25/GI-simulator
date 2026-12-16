import type { Element } from './types';

export const ELEMENT_NAMES: Record<Element, string> = {
  pyro: '火', hydro: '水', anemo: '风', electro: '雷', dendro: '草', cryo: '冰', geo: '岩',
};

/** 每个元素：浅底、深字、描边、实色（条形图与小圆点）。深字在浅底上对比度均 ≥ 4.5。 */
export const ELEMENT_COLORS: Record<Element, { tint: string; ink: string; ring: string; solid: string }> = {
  pyro: { tint: '#FBE5DC', ink: '#9A3B1B', ring: '#EDA48A', solid: '#E0703F' },
  hydro: { tint: '#E1EEFA', ink: '#1F5F99', ring: '#7FB0E0', solid: '#2D6FAE' },
  anemo: { tint: '#DDF3EA', ink: '#1F6B52', ring: '#86CDB2', solid: '#3FAF8B' },
  electro: { tint: '#EEE3F8', ink: '#5E3A8A', ring: '#BFA0E0', solid: '#9467C7' },
  dendro: { tint: '#E7F1D8', ink: '#476A1E', ring: '#A9CB7C', solid: '#7AAE3C' },
  cryo: { tint: '#DDF1F6', ink: '#1B5F73', ring: '#8ECBDA', solid: '#3E9AB4' },
  geo: { tint: '#F6ECD3', ink: '#7A5A14', ring: '#DDBF77', solid: '#C99A2E' },
};

export const WEAPON_NAMES: Record<string, string> = {
  sword: '单手剑', claymore: '双手剑', polearm: '长柄武器', bow: '弓', catalyst: '法器',
};

export const STAT_NAMES: Record<string, string> = {
  flat_hp: '生命值', flat_attack: '攻击力', flat_defense: '防御力',
  hp_percent: '生命值 %', attack_percent: '攻击力 %', defense_percent: '防御力 %',
  crit_rate: '暴击率 %', crit_damage: '暴击伤害 %', elemental_mastery: '元素精通', energy_recharge: '元素充能效率 %',
  healing_bonus: '治疗加成 %', physical_damage_bonus: '物理伤害 %',
  pyro_damage_bonus: '火元素伤害 %', hydro_damage_bonus: '水元素伤害 %', anemo_damage_bonus: '风元素伤害 %',
  electro_damage_bonus: '雷元素伤害 %', dendro_damage_bonus: '草元素伤害 %', cryo_damage_bonus: '冰元素伤害 %',
  geo_damage_bonus: '岩元素伤害 %',
};

/** 主词条下拉框里的短名。 */
export const MAIN_STAT_NAMES: Record<string, string> = {
  ...Object.fromEntries(Object.entries(STAT_NAMES).map(([k, v]) => [k, v.replace(' %', '')])),
  hp_percent: '生命值%', attack_percent: '攻击力%', defense_percent: '防御力%',
};

/** 换武器对比里说明挪了哪些副词条时用的短名。 */
export const SUBSTAT_SHORT_NAMES: Record<string, string> = {
  crit_rate: '暴击', crit_damage: '暴伤', energy_recharge: '充能', elemental_mastery: '精通',
  attack_percent: '攻击%', hp_percent: '生命%', defense_percent: '防御%',
  flat_attack: '固定攻击', flat_hp: '固定生命', flat_defense: '固定防御',
};

/** 五星副词条单次提升的平均值，用来把合计换算成「约几条」。 */
export const WEAPON_MAIN_STATS: Record<string, string> = {
  FIGHT_PROP_CRITICAL: '暴击率', FIGHT_PROP_CRITICAL_HURT: '暴击伤害', FIGHT_PROP_ATTACK_PERCENT: '攻击力',
  FIGHT_PROP_HP_PERCENT: '生命值', FIGHT_PROP_DEFENSE_PERCENT: '防御力', FIGHT_PROP_CHARGE_EFFICIENCY: '元素充能效率',
  FIGHT_PROP_ELEMENT_MASTERY: '元素精通', FIGHT_PROP_PHYSICAL_ADD_HURT: '物理伤害加成',
};

export const PANEL_FIELDS: [string, string, 'flat' | 'percent'][] = [
  ['hp', '生命', 'flat'], ['attack', '攻击', 'flat'], ['defense', '防御', 'flat'], ['elemental_mastery', '精通', 'flat'],
  ['energy_recharge', '充能', 'percent'], ['crit_rate', '暴击', 'percent'], ['crit_damage', '暴伤', 'percent'],
];

export type ActionTone = 'skill' | 'burst' | 'move' | 'plain';

const ACTION_LABELS: Record<string, [string, ActionTone]> = {
  skill: ['战技 E', 'skill'], skill_hold: ['长按 E', 'skill'], skill_recast: ['再按 E', 'skill'],
  skill_stride: ['战技位移', 'skill'], burst: ['爆发 Q', 'burst'],
  normal: ['普攻', 'plain'], charged_attack: ['重击', 'plain'],
  low_plunge: ['低空下落', 'plain'], high_plunge: ['高空下落', 'plain'],
  dash: ['闪避', 'move'], jump: ['跳跃', 'move'],
  aimed_shot: ['瞄准射击', 'plain'], skill_exit: ['退出战技状态', 'skill'],
};

/** 积木弹窗里参数的中文说明（每个角色的含义见 BATTLE.md）；没有收录的参数只显示参数名。 */
export const PARAM_LABELS: Record<string, string> = {
  // 通用
  travel: '飞行帧数', hold: '长按 / 蓄力（帧数或档位）', weakspot: '命中弱点（1 = 是）', ticks: '只算前几跳',
  targets: '命中敌人数',
  // 动作衔接
  short: '提前 20 帧接下落（1 = 是）', early_cancel: '收回指令不出手（1 = 是）', charge_cancel: '冲刺取消重击（1 = 是）',
  final: '立即终结重击（1 = 是）', buffered: '可跳过的起手帧数', glide_cancel: '滑翔取消（1 = 是）',
  f: '延长移动帧数', frames: '持续到第几帧',
  // 战技 / 爆发细节
  release: '扔出炸弹（0 = 只触发施放，接爆发取消）', bounce: '弹跳次数', mine: '诡雷数量', mine_delay: '诡雷引爆延迟帧数',
  short_hold: '最短长按（1 = 是）',
  bomblets: '冷冻炸弹数量', bomb_delay: '冷冻炸弹延迟帧数', a4_delay: '辣椒消失后几帧拾取', beams: '射线次数',
  bunny: '引爆兔兔伯爵（1 = 是）', dot: '持续伤害次数', explosion: '爆炸命中（1 = 是）',
  enter: '敌人进出领域次数', enter_delay: '进出间隔帧数', illusion_delay: '水影延迟帧数',
  kindling_travel: '焰硝矢飞行帧数', nostele: '不立岩脊（1 = 是）', pickup: '拾取零食（0 = 自爆）',
  pickup_droplets: '吸收水滴数', prestack: '预叠 1 层（1 = 是）', skip_ticks: '推迟首次发射（× 15 帧）',
  stacks: '能量层数', ushihit: '阿丑受击次数（0～3）', c6_travel: '六命追加箭飞行帧数',
  pyrotechnic_travel: '礼花术弹飞行帧数', wreath: '藏蕴花矢延迟帧数',
  counter: '捉浪受击次数（0～2）', perfect: '蓄力 / 举盾时受击（1 = 是）', hits: '命中敌人数', man_chai_delay: '文仔返回会合帧数',
  noscreen: '不保留璇玑屏（1 = 是）', jade: '爆发本体宝石数', screen: '璇玑屏额外宝石数',
  beacons: '消耗递变信标数', c2_travel: '二命镇灵炮飞行帧数',
  nobehind: '不从背后命中（1 = 是）', no_limit: '取消 5 秒旋转上限（1 = 是）', extend: '六命爆发延长秒数（0～10）',
  // 旅行者
  hold_ticks: '长按切割 / 露滴次数', no_meteorite: '不留下陨石（1 = 是）', construct_limit: '留下岩壁数',
  max_amulets: '勾玉数量上限', amulet_delay: '勾玉最早拾取帧数',
};

/** 在积木弹窗里直接用勾选框设置（1 = 是）的参数：chip 是积木上的短标记，label 是勾选框的说明。 */
export const PARAM_TOGGLES: Record<string, { chip: string; label: string }> = {
  collision: { chip: '撞敌', label: '撞到敌人（另算下坠期间伤害）' },
  hold_c4: { chip: '四命追击', label: '接普攻，打出四命追击' },
};

/** 积木上的参数：勾选的参数（如下落的 collision=1）显示为短标记，其余参数照原样放在方括号里。 */
function paramDetail(inner: string): string | undefined {
  const parts = inner.split(',').map((p) => p.replace(/\s+/g, '')).filter(Boolean);
  const toggles = Object.keys(PARAM_TOGGLES);
  const marks = toggles.filter((param) => parts.includes(`${param}=1`)).map((param) => `·${PARAM_TOGGLES[param].chip}`);
  const rest = parts.filter((p) => !toggles.includes(p.split('=')[0]));
  const text = [...marks, rest.length ? `[${rest.join(',')}]` : ''].join('');
  return text || undefined;
}

/** 积木上显示的中文名；带参数的动作显示参数，不认识的动作原样显示。labels 是角色专属动作的中文名，优先使用。 */
export function actionLabel(name: string, labels?: Record<string, string>): { label: string; tone: ActionTone; detail?: string } {
  const bracket = name.indexOf('[');
  const base = bracket >= 0 ? name.slice(0, bracket) : name;
  const detail = bracket >= 0 ? paramDetail(name.slice(bracket + 1, -1)) : undefined;
  const walk = /^walk_(\d+)$/.exec(base);
  if (walk) return { label: `走 ${walk[1]} 帧`, tone: 'move', detail };
  const normal = /^normal_attack_(\d+)$/.exec(base);
  if (normal) return { label: `普攻第 ${normal[1]} 段`, tone: 'plain', detail };
  const known = ACTION_LABELS[base];
  const own = labels?.[base];
  if (own) return { label: own, tone: known?.[1] ?? (base.startsWith('skill') ? 'skill' : base.startsWith('burst') ? 'burst' : 'plain'), detail };
  return known ? { label: known[0], tone: known[1], detail } : { label: base, tone: 'plain', detail };
}

export function formatNumber(value: number, digits = 0): string {
  return value.toLocaleString('zh-CN', { minimumFractionDigits: digits, maximumFractionDigits: digits });
}

export function formatPercent(fraction: number, digits = 1): string {
  return `${(fraction * 100).toFixed(digits)}%`;
}

export function formatSeconds(frames: number): string {
  return `${(frames / 60).toFixed(1)} 秒`;
}
