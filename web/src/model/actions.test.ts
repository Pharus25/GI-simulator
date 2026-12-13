import { describe, expect, it } from 'vitest';
import { acceptedParams, actionParam, numberParams, pickableActions, toggleParams, withActionParam } from './actions';
import { actionLabel } from './labels';
import type { CatalogCharacter } from './types';

const yoimiya: CatalogCharacter = {
  key: 'yoimiya', id: 10000049, name: '宵宫', element: 'pyro', weapon: 'bow',
  actions: ['skill', 'burst', 'normal', 'charged_attack', 'dash', 'jump'],
  more_actions: ['aimed_shot'],
  action_params: { normal: ['travel'], normal_attack_1: ['travel'], charged_attack: ['hold', 'travel'], aimed_shot: ['travel'] },
  action_labels: { aimed_shot: '瞄准射击', aurous_blaze: '琉金火光·爆炸' },
};

describe('pickableActions', () => {
  it('offers the common actions and the character\'s other actions as blocks', () => {
    expect(pickableActions(yoimiya)).toEqual(['skill', 'burst', 'normal', 'charged_attack', 'dash', 'jump', 'aimed_shot']);
    expect(pickableActions(undefined)).toEqual([]);
  });

  it('lists the parameters a block accepts', () => {
    expect(acceptedParams('charged_attack[hold=1]', yoimiya)).toEqual(['hold', 'travel']);
    expect(acceptedParams('skill', yoimiya)).toEqual([]);
  });
});

describe('parameters set with a checkbox', () => {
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

  it('are offered only on actions that declare them', () => {
    expect(toggleParams('high_plunge[collision=1]', sucrose)).toEqual(['collision']);
    expect(numberParams('high_plunge', sucrose)).toEqual([]);
    expect(toggleParams('charged_attack', yoimiya)).toEqual([]);
    expect(numberParams('charged_attack', yoimiya)).toEqual(['hold', 'travel']);
  });

  it('label the block instead of showing the raw parameter', () => {
    expect(actionLabel('low_plunge[collision=1]')).toEqual({ label: '低空下落', tone: 'plain', detail: '·撞敌' });
    expect(actionLabel('low_plunge[short=1,collision=1]').detail).toBe('·撞敌[short=1]');
    expect(actionLabel('low_plunge[short=1]').detail).toBe('[short=1]');
    expect(actionLabel('skill_hold[hold_c4=1]', { skill_hold: '长按 E·一段蓄力' }))
      .toEqual({ label: '长按 E·一段蓄力', tone: 'skill', detail: '·四命追击' });
  });
});
