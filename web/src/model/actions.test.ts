import { describe, expect, it } from 'vitest';
import { actionSuggestions, checkCustomAction, filterSuggestions } from './actions';
import type { CatalogCharacter } from './types';

const yoimiya: CatalogCharacter = {
  key: 'yoimiya', id: 10000049, name: '宵宫', element: 'pyro', weapon: 'bow',
  actions: ['skill', 'burst', 'normal', 'charged_attack', 'dash', 'jump'],
  more_actions: ['aimed_shot'],
  action_params: { normal: ['travel'], normal_attack_1: ['travel'], charged_attack: ['hold', 'travel'], aimed_shot: ['travel'] },
  action_labels: { aimed_shot: '瞄准射击', aurous_blaze: '琉金火光·爆炸' },
};

describe('actionSuggestions', () => {
  it('lists extra actions and buttons that take parameters', () => {
    const list = actionSuggestions(yoimiya);
    expect(list.map((s) => s.name)).toEqual(['aimed_shot', 'normal', 'charged_attack']);
    expect(list[1]).toEqual({ name: 'normal', label: '普攻', params: ['travel'] });
    expect(list.find((s) => s.name === 'charged_attack')?.params).toEqual(['hold', 'travel']);
  });

  it('filters by name or label, ignoring parameters', () => {
    const list = actionSuggestions(yoimiya);
    expect(filterSuggestions(list, 'aimed[tr').map((s) => s.name)).toEqual(['aimed_shot']);
    expect(filterSuggestions(list, '瞄准').map((s) => s.name)).toEqual(['aimed_shot']);
  });
});

describe('character labels', () => {
  it('prefer the character\'s own names', () => {
    expect(actionSuggestions({ ...yoimiya, action_labels: { aimed_shot: '瞄准' } })[0].label).toBe('瞄准');
  });
});

describe('checkCustomAction', () => {
  it('accepts known actions and normalizes parameters', () => {
    expect(checkCustomAction(' aimed_shot ', yoimiya)).toEqual({ ok: true, name: 'aimed_shot' });
    expect(checkCustomAction('charged_attack[hold = 1, travel=20]', yoimiya)).toEqual({ ok: true, name: 'charged_attack[hold=1,travel=20]' });
    expect(checkCustomAction('normal[travel=20]', yoimiya)).toEqual({ ok: true, name: 'normal[travel=20]' });
    // 单独某一段普攻不在候选里，但手写仍然接受。
    expect(checkCustomAction('normal_attack_7', yoimiya).ok).toBe(true);
    expect(checkCustomAction('normal_attack_1[travel=5]', yoimiya).ok).toBe(true);
    expect(checkCustomAction('walk_12', yoimiya).ok).toBe(true);
    // 自动触发的动作不在候选里，手写仍然接受。
    expect(checkCustomAction('aurous_blaze', yoimiya).ok).toBe(true);
  });

  it('explains what is wrong', () => {
    expect(checkCustomAction('fly', yoimiya)).toMatchObject({ ok: false, message: expect.stringContaining('没有「fly」') });
    expect(checkCustomAction('skill[hold=1]', yoimiya)).toMatchObject({ ok: false, message: expect.stringContaining('不接受参数') });
    expect(checkCustomAction('charged_attack[speed=1]', yoimiya)).toMatchObject({ ok: false, message: expect.stringContaining('hold、travel') });
    expect(checkCustomAction('charged_attack[hold=]', yoimiya)).toMatchObject({ ok: false, message: expect.stringContaining('名字=整数') });
    expect(checkCustomAction('charged_attack[hold=1,hold=2]', yoimiya)).toMatchObject({ ok: false, message: expect.stringContaining('两次') });
    expect(checkCustomAction('Skill', yoimiya).ok).toBe(false);
  });
});
