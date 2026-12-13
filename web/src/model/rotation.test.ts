import { describe, expect, it } from 'vitest';
import { cloneItem, cloneStep, insertAction, insertAt, moveItem, wrapRange, type ActionItem, type Step } from './rotation';

const N = (count = 1): ActionItem => ({ kind: 'action', name: 'attack', count });
const E: ActionItem = { kind: 'action', name: 'skill', count: 1 };
const Q: ActionItem = { kind: 'action', name: 'burst', count: 1 };

describe('insertAt', () => {
  it('inserts at the start, middle and end', () => {
    expect(insertAt([1, 2, 3], 0, 0)).toEqual([0, 1, 2, 3]);
    expect(insertAt([1, 2, 3], 1, 9, 8)).toEqual([1, 9, 8, 2, 3]);
    expect(insertAt([1, 2, 3], 3, 4)).toEqual([1, 2, 3, 4]);
  });

  it('leaves the original list alone', () => {
    const list = [1, 2];
    insertAt(list, 1, 5);
    expect(list).toEqual([1, 2]);
  });
});

describe('cloneStep / cloneItem', () => {
  it('deep-copies repeat blocks and groups', () => {
    const step: Step = {
      kind: 'repeat',
      times: 2,
      steps: [{ kind: 'actor', actor: 'furina', items: [{ kind: 'group', items: [N(2), E], times: 2 }] }],
    };
    const copy = cloneStep(step);
    expect(copy).toEqual(step);
    expect(copy).not.toBe(step);
    if (copy.kind !== 'repeat' || copy.steps[0].kind !== 'actor' || copy.steps[0].items[0].kind !== 'group') throw new Error('shape');
    copy.steps[0].items[0].items.push(Q);
    expect(step.kind === 'repeat' && step.steps[0].kind === 'actor' && step.steps[0].items[0].kind === 'group' && step.steps[0].items[0].items).toHaveLength(2);

    const group: ActionItem = { kind: 'group', items: [E], times: 3 };
    const groupCopy = cloneItem(group);
    expect(groupCopy).toEqual(group);
    expect(groupCopy).not.toBe(group);
  });
});

describe('insertAction', () => {
  it('inserts at the gap and returns the gap after the new action', () => {
    const first = insertAction([E, Q], [1], 'attack');
    expect(first.items).toEqual([E, N(), Q]);
    expect(first.next).toEqual([2]);
    // 在同一个缝隙里再插同名动作：合并进刚插入的普攻，缝隙不动
    const second = insertAction(first.items, first.next, 'attack');
    expect(second.items).toEqual([E, N(2), Q]);
    expect(second.next).toEqual([2]);
  });

  it('inserts at the very start and at the end', () => {
    expect(insertAction([Q], [0], 'skill')).toEqual({ items: [E, Q], next: [1] });
    expect(insertAction([Q], [1], 'skill')).toEqual({ items: [Q, E], next: [2] });
    expect(insertAction([], [0], 'skill')).toEqual({ items: [E], next: [1] });
  });

  it('works inside groups', () => {
    const items: ActionItem[] = [Q, { kind: 'group', items: [N(), E], times: 2 }];
    expect(insertAction(items, [1, 1], 'burst')).toEqual({ items: [Q, { kind: 'group', items: [N(), Q, E], times: 2 }], next: [1, 2] });
    expect(insertAction(items, [1, 2], 'burst')).toEqual({ items: [Q, { kind: 'group', items: [N(), E, Q], times: 2 }], next: [1, 3] });
  });

  it('inserts before a whole group', () => {
    const items: ActionItem[] = [{ kind: 'group', items: [N()], times: 2 }];
    expect(insertAction(items, [0], 'skill')).toEqual({ items: [E, ...items], next: [1] });
  });
});

describe('wrapRange', () => {
  const G = (...items: ActionItem[]): ActionItem => ({ kind: 'group', items, times: 2 });

  it('wraps a run of actions in either direction', () => {
    const expected = { items: [E, G(N(2), Q), E], path: [1] };
    expect(wrapRange([E, N(2), Q, E], [1], [2])).toEqual(expected);
    expect(wrapRange([E, N(2), Q, E], [2], [1])).toEqual(expected);
  });

  it('takes a whole group along when one end is inside it', () => {
    expect(wrapRange([E, G(N(), Q), E], [0], [1, 0])).toEqual({ items: [G(E, G(N(), Q)), E], path: [0] });
  });

  it('wraps part of a group in place', () => {
    expect(wrapRange([G(E, N(), Q)], [0, 1], [0, 2])).toEqual({ items: [G(E, G(N(), Q))], path: [0, 1] });
  });

  it('does not nest when the range already has its own count', () => {
    const items = [E, G(N(), Q)];
    expect(wrapRange(items, [0], [0])).toEqual({ items, path: [0] });
    expect(wrapRange(items, [1, 0], [1, 1])).toEqual({ items, path: [1] });
    expect(wrapRange(items, [1, 0], [1])).toEqual({ items, path: [1] });
  });
});

describe('moveItem', () => {
  it('swaps with the neighbour and reports the new path', () => {
    expect(moveItem([E, Q, N()], [1], -1)).toEqual({ items: [Q, E, N()], path: [0] });
    expect(moveItem([E, Q, N()], [1], 1)).toEqual({ items: [E, N(), Q], path: [2] });
  });

  it('stays put at either end', () => {
    const items = [E, Q];
    expect(moveItem(items, [0], -1)).toEqual({ items, path: [0] });
    expect(moveItem(items, [1], 1)).toEqual({ items, path: [1] });
  });

  it('moves inside a group without leaving it', () => {
    const items: ActionItem[] = [Q, { kind: 'group', items: [N(), E], times: 2 }];
    expect(moveItem(items, [1, 1], -1)).toEqual({ items: [Q, { kind: 'group', items: [E, N()], times: 2 }], path: [1, 0] });
    expect(moveItem(items, [1, 0], -1).items).toEqual(items);
  });

  it('moves a whole group', () => {
    const group: ActionItem = { kind: 'group', items: [N()], times: 2 };
    expect(moveItem([Q, group], [1], -1)).toEqual({ items: [group, Q], path: [0] });
  });
});
