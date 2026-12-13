import { PARAM_TOGGLES } from './labels';
import type { CatalogCharacter } from './types';

const PARAM = /^\s*([a-z_][a-z0-9_]*)\s*=\s*(-?\d+)\s*$/;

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

/** 这个动作接受的参数名（来自引擎目录）。 */
export function acceptedParams(name: string, info: CatalogCharacter | undefined): string[] {
  return info?.action_params?.[name.split('[')[0]] ?? [];
}

/** 这个动作用勾选框设置的参数（如下落的「撞到敌人」，``collision=1``），见 PARAM_TOGGLES。 */
export function toggleParams(name: string, info: CatalogCharacter | undefined): string[] {
  return acceptedParams(name, info).filter((param) => param in PARAM_TOGGLES);
}

/** 这个动作用数字框设置的其他参数。 */
export function numberParams(name: string, info: CatalogCharacter | undefined): string[] {
  return acceptedParams(name, info).filter((param) => !(param in PARAM_TOGGLES));
}

/** 「添加动作」菜单里的全部积木：常用动作加上角色的其他手写动作（如瞄准射击），只点选、不需要输入。 */
export function pickableActions(info: CatalogCharacter | undefined): string[] {
  if (!info) return [];
  return [...info.actions, ...(info.more_actions ?? []).filter((name) => !info.actions.includes(name))];
}
