import assert from 'node:assert/strict';
import { test } from 'node:test';
import { api } from '../src/api.js';
import { plateLetters, vehicleChanges, vehiclePayload, vehicleValidation } from '../src/vehicles.js';

const example = { model_id: '12', plate_left: '۰۱', plate_letter: 'الف', plate_serial: '٠٠٢', plate_region: '۰۳' };
const json = (data, status = 200) => new Response(JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });

test('plate normalization preserves leading zeros and sends only the five writable fields', () => {
  const data = vehiclePayload({ ...example, owner_id: 99, plate_number: 'ignored', brand_id: 4, vehicle_type: 'CAR' });
  assert.deepEqual(data, { model_id: 12, plate_left: '01', plate_letter: 'الف', plate_serial: '002', plate_region: '03' });
  assert.equal(vehicleValidation(data), '');
  assert.equal(plateLetters.length, 24);
  for (const invalid of [{ model_id: 0 }, { plate_left: '1' }, { plate_serial: '1234' }, { plate_region: 'A2' }, { plate_letter: 'ا' }]) {
    assert.ok(vehicleValidation({ ...data, ...invalid }));
  }
  assert.deepEqual(vehicleChanges({ ...data, plate_region: '04' }, data), { plate_region: '04' });
  assert.deepEqual(vehicleChanges(data, data), {});
});

test('vehicle operations use bearer authentication, exact routes and partial PATCH; DELETE accepts 204', async t => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  const calls = [];
  globalThis.fetch = async (path, options) => {
    if (path === '/auth/login') return json({ access_token: 'vehicle-test-token' });
    if (path === '/auth/me') return json({ id: 1, role: 'CUSTOMER' });
    assert.equal(options.headers.Authorization, 'Bearer vehicle-test-token');
    assert.equal(options.credentials, 'include');
    calls.push([path, options.method, options.body && JSON.parse(options.body)]);
    return options.method === 'DELETE' ? new Response(null, { status: 204 }) : json([]);
  };
  await api.login('09123456789', 'Passw0rd1');
  const data = vehiclePayload(example);
  await api.vehicleBrands(); await api.vehicleModels(2); await api.listVehicles();
  await api.createVehicle(data); await api.updateVehicle(8, { plate_region: '04' });
  assert.equal(await api.deleteVehicle(8), null);
  assert.deepEqual(calls, [
    ['/vehicle-brands', 'GET', undefined], ['/vehicle-brands/2/models', 'GET', undefined],
    ['/vehicles', 'GET', undefined], ['/vehicles', 'POST', data],
    ['/vehicles/8', 'PATCH', { plate_region: '04' }], ['/vehicles/8', 'DELETE', undefined],
  ]);
});

test('vehicle conflicts never display the phone registration error; malformed responses and permission errors are readable', async t => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  for (const status of [403, 404, 409, 422, 503]) {
    globalThis.fetch = async () => json({ detail: 'internal backend text' }, status);
    await assert.rejects(api.createVehicle(vehiclePayload(example)), error => error.status === status && !error.message.includes('تلفن') && !error.message.includes('internal'));
  }
  globalThis.fetch = async () => new Response('<html>missing API</html>');
  await assert.rejects(api.listVehicles(), error => error.message.includes('خودرو'));
});

test('expired vehicle requests share the existing refresh flow and retry once with the replacement token', async t => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  let refreshes = 0;
  globalThis.fetch = async (path, options) => {
    if (path === '/auth/login') return json({ access_token: 'expired-vehicle-token' });
    if (path === '/auth/me') return json({ id: 1, role: 'CUSTOMER' });
    if (path === '/auth/refresh') { refreshes++; return json({ access_token: 'new-vehicle-token' }); }
    return options.headers.Authorization === 'Bearer new-vehicle-token' ? json([]) : json({}, 401);
  };
  await api.login('09123456789', 'Passw0rd1');
  await Promise.all([api.listVehicles(), api.vehicleBrands()]);
  assert.equal(refreshes, 1);
});

test('expired refresh on a vehicle request reports session expiry instead of incorrect phone credentials', async t => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  const calls = [];
  globalThis.fetch = async path => { calls.push(path); return json({}, 401); };
  await assert.rejects(api.listVehicles(), error => error.status === 401 && error.message.includes('نشست') && !error.message.includes('تلفن'));
  assert.deepEqual(calls, ['/vehicles', '/auth/refresh']);
});
