import { describe, expect, it } from 'vitest';
import { cloneItem, cloneStep, insertActionBefore, insertAt, moveItem, type ActionItem, type Step } from './rotation';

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

describe('insertActionBefore', () => {
  it('inserts before the target and moves the target along', () => {
    const first = insertActionBefore([E, Q], [1], 'attack');
    expect(first.items).toEqual([E, N(), Q]);
    expect(first.target).toEqual([2]);
    // 再往 Q 前面插同名动作：合并进刚插入的普攻，Q 的位置不变
    const second = insertActionBefore(first.items, first.target, 'attack');
    expect(second.items).toEqual([E, N(2), Q]);
    expect(second.target).toEqual([2]);
  });

  it('inserts at the very start', () => {
    expect(insertActionBefore([Q], [0], 'skill')).toEqual({ items: [E, Q], target: [1] });
  });

  it('works inside groups', () => {
    const items: ActionItem[] = [Q, { kind: 'group', items: [N(), E], times: 2 }];
    const result = insertActionBefore(items, [1, 1], 'dash');
    expect(result.items).toEqual([Q, { kind: 'group', items: [N(), { kind: 'action', name: 'dash', count: 1 }, E], times: 2 }]);
    expect(result.target).toEqual([1, 2]);
  });

  it('inserts before a whole group', () => {
    const items: ActionItem[] = [{ kind: 'group', items: [N()], times: 2 }];
    expect(insertActionBefore(items, [0], 'skill')).toEqual({ items: [E, ...items], target: [1] });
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
