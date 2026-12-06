import { actionLabel } from './labels';
import type { CatalogCharacter } from './types';

/** 「其他动作」文本框的候选：不在按钮里的动作，加上按钮里能带参数的动作。 */
export interface ActionSuggestion {
  name: string;
  label: string;
  params: string[];
}

const NAME = /^[a-z0-9_]+$/;
const PARAM = /^\s*([a-z_][a-z0-9_]*)\s*=\s*(-?\d+)\s*$/;

export function actionSuggestions(info: CatalogCharacter | undefined): ActionSuggestion[] {
  if (!info) return [];
  const params = info.action_params ?? {};
  const names = [...(info.more_actions ?? []), ...info.actions.filter((name) => params[name])];
  return names.map((name) => {
    const { label } = actionLabel(name, info.action_labels);
    return { name, label: label === name ? '' : label, params: params[name] ?? [] };
  });
}

/** 按输入筛选候选：动作名或中文名包含输入（忽略参数部分）。 */
export function filterSuggestions(suggestions: ActionSuggestion[], text: string): ActionSuggestion[] {
  const query = text.split('[')[0].trim().toLowerCase();
  if (!query) return suggestions;
  return suggestions.filter((s) => s.name.includes(query) || s.label.includes(query));
}

/** 动作名里某个参数的值（``low_plunge[collision=1]`` → 1）；没有这个参数时为 undefined。 */
export function actionParam(name: string, param: string): number | undefined {
  const bracket = name.indexOf('[');
  if (bracket < 0) return undefined;
  for (const part of name.slice(bracket + 1, -1).split(',')) {
    const match = PARAM.exec(part);
    if (match && match[1] === param) return Number(match[2]);
  }
  return undefined;
}

/** 设置或去掉（value 为 undefined）动作名里的一个参数，其他参数保持原样。 */
export function withActionParam(name: string, param: string, value: number | undefined): string {
  const bracket = name.indexOf('[');
  const base = bracket >= 0 ? name.slice(0, bracket) : name;
  const parts = bracket >= 0 ? name.slice(bracket + 1, -1).split(',').map((p) => p.replace(/\s+/g, '')).filter(Boolean) : [];
  const kept = parts.filter((p) => PARAM.exec(p)?.[1] !== param);
  if (value !== undefined) kept.push(`${param}=${value}`);
  return kept.length ? `${base}[${kept.join(',')}]` : base;
}

/** 下落动作能否勾选「撞到敌人」（下坠期间伤害，``collision=1``）。 */
export function acceptsCollision(name: string, info: CatalogCharacter | undefined): boolean {
  const base = name.split('[')[0];
  return !!info?.action_params?.[base]?.includes('collision');
}

export type ActionCheck = { ok: true; name: string } | { ok: false; message: string };

/**
 * 检查手写的动作名，规则与引擎一致（battle/config.py 的 _talent_category、battle/timing.py 的 split_action、
 * 运行时的参数名检查）。目录里没有这个角色时不检查。
 */
export function checkCustomAction(text: string, info: CatalogCharacter | undefined): ActionCheck {
  const raw = text.trim();
  if (!raw) return { ok: false, message: '先输入动作名。' };
  const bracket = raw.indexOf('[');
  const base = (bracket >= 0 ? raw.slice(0, bracket) : raw).trim();
  if (!NAME.test(base)) return { ok: false, message: '动作名只能用小写英文字母、数字和下划线。' };
  if (!info) return { ok: true, name: raw };
  // 引擎自动切换的形态（如七相一闪普攻）不在候选里，但手写也接受。
  const known = info.actions.includes(base) || (info.more_actions ?? []).includes(base) || base in (info.action_labels ?? {})
    || /^normal_attack_[1-9]\d*$/.test(base) || /^walk_\d+$/.test(base);
  if (!known) return { ok: false, message: `${info.name}没有「${base}」这个动作，可以从下面的列表里选。` };
  if (bracket < 0) return { ok: true, name: base };
  if (!raw.endsWith(']')) return { ok: false, message: '参数要写在方括号里，例如 charged_attack[hold=1]。' };
  const accepted = info.action_params?.[base] ?? [];
  if (!accepted.length) return { ok: false, message: `「${base}」不接受参数。` };
  const seen = new Set<string>();
  const parts = raw.slice(bracket + 1, -1).split(',');
  for (const part of parts) {
    const match = PARAM.exec(part);
    if (!match) return { ok: false, message: `参数「${part.trim()}」要写成 名字=整数。` };
    if (!accepted.includes(match[1])) return { ok: false, message: `「${base}」没有参数 ${match[1]}，可用的有：${accepted.join('、')}。` };
    if (seen.has(match[1])) return { ok: false, message: `参数 ${match[1]} 写了两次。` };
    seen.add(match[1]);
  }
  return { ok: true, name: `${base}[${parts.map((p) => p.replace(/\s+/g, '')).join(',')}]` };
}
