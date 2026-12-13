import { useEffect, useRef, useState } from 'react';
import type { Plan } from '../model/rotation';

const LIMIT = 100;

export interface PlanHistory {
  /** 改手法并记一笔；连续几次带同一个 tag 的改动（打字）合成一笔。 */
  change: (plan: Plan, tag?: string) => void;
  /** 让下一次带 tag 的改动另起一笔。 */
  split: () => void;
  undo?: () => void;
  redo?: () => void;
}

/** 手法的撤销与重做。手法被别处换掉（载入配队、换角色）时清空记录。 */
export function usePlanHistory(plan: Plan, onChange: (plan: Plan) => void): PlanHistory {
  const [{ past, future }, setHistory] = useState<{ past: Plan[]; future: Plan[] }>({ past: [], future: [] });
  const known = useRef(plan);
  const lastTag = useRef<string | undefined>(undefined);
  useEffect(() => {
    if (plan === known.current) return;
    known.current = plan;
    lastTag.current = undefined;
    setHistory({ past: [], future: [] });
  }, [plan]);

  const go = (next: Plan, history: { past: Plan[]; future: Plan[] }, tag?: string) => {
    known.current = next;
    lastTag.current = tag;
    setHistory(history);
    onChange(next);
  };
  return {
    change: (next, tag) => {
      if (next === plan) return;
      const merge = tag !== undefined && tag === lastTag.current;
      go(next, { past: merge ? past : [...past, plan].slice(-LIMIT), future: [] }, tag);
    },
    split: () => { lastTag.current = undefined; },
    undo: past.length ? () => go(past[past.length - 1], { past: past.slice(0, -1), future: [plan, ...future] }) : undefined,
    redo: future.length ? () => go(future[0], { past: [...past, plan], future: future.slice(1) }) : undefined,
  };
}
