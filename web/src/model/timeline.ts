import { ELEMENT_NAMES } from './labels';
import type { Element, Timeline } from './types';

/** 一段在场时间：actor 从 start 到 end（不含）在场。 */
export interface OnField {
  actor: number;
  start: number;
  end: number;
}

/** 由开场在场角色和每次切人得到各角色的在场区间；切人在登场那一帧生效。 */
export function onFieldSpans(timeline: Timeline, duration: number): OnField[] {
  const spans: OnField[] = [];
  let actor = timeline.initial_active;
  let start = 0;
  for (const swap of timeline.swaps) {
    if (swap.frame > start) spans.push({ actor, start, end: swap.frame });
    actor = swap.to;
    start = swap.frame;
  }
  if (duration > start) spans.push({ actor, start, end: duration });
  return spans;
}

/** 某一帧在场的角色。 */
export function activeAt(spans: OnField[], frame: number): number | null {
  return spans.find((s) => frame >= s.start && frame < s.end)?.actor ?? spans.at(-1)?.actor ?? null;
}

const ELEMENT_BY_NAME = new Map(Object.entries(ELEMENT_NAMES).map(([key, name]) => [name, key as Element]));

/** 伤害日志里的中文元素名（「火」等）对应的元素；物理与未知返回 null。 */
export function elementOf(label: string | null | undefined): Element | null {
  return (label && ELEMENT_BY_NAME.get(label)) || null;
}

/** 伤害点的半径：按伤害占全场最高一击的比例开方，最小也看得见。 */
export function dotRadius(amount: number, max: number): number {
  return 2.5 + 5.5 * Math.sqrt(max > 0 ? Math.max(0, amount) / max : 0);
}

/** 色块里放得下的名字：全名，放不下就用「·」后的部分，再不行只写第几段。 */
export function fitLabel(label: string, width: number): string | null {
  const fits = (text: string) => width >= [...text].reduce((w, ch) => w + (ch.charCodeAt(0) > 255 ? 11 : 6.5), 8);
  const tail = label.split('·').at(-1)!.trim();
  const hit = /第 ?(\d+) ?段/.exec(label)?.[1];
  return [label, tail, hit].find((text) => text && fits(text)) ?? null;
}
