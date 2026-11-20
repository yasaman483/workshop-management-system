import assert from 'node:assert/strict';
import { test } from 'node:test';
import { fourHourSlot, savedSlots, scheduleError } from '../src/schedule.js';

test('each interval lasts exactly four hours, including minute offsets and midnight', () => {
  assert.deepEqual(fourHourSlot('08:00'), { start: '08:00', end: '12:00' });
  assert.deepEqual(fourHourSlot('08:30'), { start: '08:30', end: '12:30' });
  assert.deepEqual(fourHourSlot('20:00'), { start: '20:00', end: '24:00' });
  for (const start of ['', '8:00', '24:00', '20:01', '23:00', '08:60']) assert.equal(fourHourSlot(start), null);
});

test('saving requires days and at least one exact four-hour interval', () => {
  assert.notEqual(scheduleError([], [fourHourSlot('08:00')]), '');
  assert.notEqual(scheduleError(['شنبه'], []), '');
  assert.notEqual(scheduleError(['شنبه'], [{ start: '08:00', end: '13:00' }]), '');
  assert.equal(scheduleError(['شنبه'], [fourHourSlot('08:00')]), '');
});

test('adjacent intervals are valid while overlaps and duplicate intervals are rejected', () => {
  const days = ['شنبه', 'یکشنبه'];
  assert.equal(scheduleError(days, [fourHourSlot('12:00'), fourHourSlot('08:00')]), '');
  assert.notEqual(scheduleError(days, [fourHourSlot('08:00'), fourHourSlot('10:00')]), '');
  assert.notEqual(scheduleError(days, [fourHourSlot('08:00'), fourHourSlot('08:00')]), '');
});

test('legacy four-hour schedules remain usable; longer legacy schedules require explicit resaving', () => {
  const legacy = { days: ['شنبه'], start: '08:00', end: '18:00' };
  assert.deepEqual(savedSlots(legacy), []);
  assert.deepEqual(legacy, { days: ['شنبه'], start: '08:00', end: '18:00' });
  assert.deepEqual(savedSlots({ start: '08:00', end: '12:00' }), [fourHourSlot('08:00')]);
  const current = { slots: [fourHourSlot('08:00'), fourHourSlot('12:00')] };
  assert.deepEqual(savedSlots(current), current.slots);
});
