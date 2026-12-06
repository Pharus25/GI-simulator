import { describe, expect, it } from 'vitest';
import { acceptsCollision, actionParam, actionSuggestions, checkCustomAction, filterSuggestions, withActionParam } from './actions';
import { actionLabel } from './labels';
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

describe('plunge collision toggle', () => {
  const sucrose: CatalogCharacter = { ...yoimiya, key: 'sucrose', actions: [...yoimiya.actions, 'low_plunge', 'high_plunge'],
    action_params: { low_plunge: ['collision'], high_plunge: ['collision'] } };

  it('reads, sets and clears one parameter, keeping the others', () => {
    expect(actionParam('low_plunge[collision=1]', 'collision')).toBe(1);
    expect(actionParam('low_plunge', 'collision')).toBeUndefined();
    expect(withActionParam('low_plunge', 'collision', 1)).toBe('low_plunge[collision=1]');
    expect(withActionParam('low_plunge[short=1]', 'collision', 1)).toBe('low_plunge[short=1,collision=1]');
    expect(withActionParam('low_plunge[short=1,collision=1]', 'collision', undefined)).toBe('low_plunge[short=1]');
    expect(withActionParam('low_plunge[collision=1]', 'collision', undefined)).toBe('low_plunge');
  });

  it('is offered only on plunges that declare it', () => {
    expect(acceptsCollision('high_plunge[collision=1]', sucrose)).toBe(true);
    expect(acceptsCollision('normal', sucrose)).toBe(false);
    expect(acceptsCollision('low_plunge', yoimiya)).toBe(false);
    expect(checkCustomAction('low_plunge[collision=1]', sucrose)).toEqual({ ok: true, name: 'low_plunge[collision=1]' });
  });

  it('labels the block instead of showing the raw parameter', () => {
    expect(actionLabel('low_plunge[collision=1]')).toEqual({ label: '低空下落', tone: 'plain', detail: '·撞敌' });
    expect(actionLabel('low_plunge[short=1,collision=1]').detail).toBe('·撞敌[short=1]');
    expect(actionLabel('low_plunge[short=1]').detail).toBe('[short=1]');
  });
});
