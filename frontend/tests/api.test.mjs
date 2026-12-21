import assert from 'node:assert/strict';
import { test } from 'node:test';
import { api, ApiError, normalizePhone, rolePath } from '../src/api.js';

const json = (data, status = 200) => new Response(JSON.stringify(data), {
  status, headers: { 'Content-Type': 'application/json' },
});

test('normalize Persian and Arabic phones; use only server-defined roles', () => {
  assert.equal(normalizePhone(' ۰۹۱۲۳۴۵۶۷۸۹ '), '09123456789');
  assert.equal(normalizePhone('٠٩١٢٣٤٥٦٧٨٩'), '09123456789');
  assert.equal(rolePath('CUSTOMER'), '/customer');
  assert.equal(rolePath('SHOP_MANAGER'), '/manager');
  assert.equal(rolePath('ADMIN'), '/admin');
  assert.equal(rolePath('invented-role'), undefined);
});

test('concurrent unauthorized profile requests share one refresh and retry with new bearer token', async t => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  let expired = false;
  let refreshes = 0;
  let retried = 0;
  globalThis.fetch = async (path, options) => {
    assert.equal(options.credentials, 'include');
    if (path === '/auth/login') return json({ access_token: 'old-token' });
    if (path === '/auth/refresh') { refreshes++; return json({ access_token: 'new-token' }); }
    if (path === '/auth/me') {
      if (expired && options.headers.Authorization === 'Bearer old-token') return json({ detail: 'expired' }, 401);
      if (expired) { assert.equal(options.headers.Authorization, 'Bearer new-token'); retried++; }
      return json({ id: 1, role: 'CUSTOMER' });
    }
    assert.fail(`Unexpected path: ${path}`);
  };
  await api.login('09123456789', 'Passw0rd1');
  expired = true;
  const profiles = await Promise.all([api.me(), api.me(), api.me()]);
  assert.equal(refreshes, 1);
  assert.equal(retried, 3);
  assert.equal(profiles.length, 3);
});

test('expired refresh fails once without an infinite retry', async t => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  const calls = [];
  globalThis.fetch = async path => { calls.push(path); return json({ detail: 'expired' }, 401); };
  await assert.rejects(api.me(), error => error instanceof ApiError && error.status === 401);
  assert.deepEqual(calls, ['/auth/me', '/auth/refresh']);
});

test('invalid login does not attempt token refresh', async t => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  const calls = [];
  globalThis.fetch = async path => { calls.push(path); return json({ detail: 'invalid' }, 401); };
  await assert.rejects(api.login('09123456789', 'wrong'), error => error.status === 401);
  assert.deepEqual(calls, ['/auth/login']);
});

test('validation response and network failures produce readable errors', async t => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  globalThis.fetch = async () => json({ detail: [{ loc: ['body', 'phone'] }] }, 422);
  await assert.rejects(api.register({}), error => error.status === 422 && error.message.includes('09123456789'));
  globalThis.fetch = async () => { throw new TypeError('network internal detail'); };
  await assert.rejects(api.login('09123456789', 'Passw0rd1'), error => error.status === 0 && !error.message.includes('network internal detail'));
});

test('logout accepts 204 and clears the in-memory bearer token', async t => {
  const original = globalThis.fetch;
  t.after(() => { globalThis.fetch = original; });
  globalThis.fetch = async path => path === '/auth/login'
    ? json({ access_token: 'logout-token' }) : json({ id: 1, role: 'CUSTOMER' });
  await api.login('09123456789', 'Passw0rd1');
  globalThis.fetch = async (path, options) => {
    if (path === '/auth/logout') return new Response(null, { status: 204 });
    assert.equal(options.headers.Authorization, undefined);
    return json({ id: 1 });
  };
  await api.logout();
  await api.me();
});

test('workshop image upload retries the same multipart body with a renewed session', async t => {
  const { request } = await import('../src/api.js');
  const form = new FormData();
  form.append('file', new Blob(['image']), 'photo.jpg');
  let uploads = 0;
  t.mock.method(globalThis, 'fetch', async (path, options) => {
    if (path === '/auth/refresh') return json({ access_token: 'renewed' });
    assert.equal(path, '/workshops/7/images');
    assert.equal(options.body, form);
    assert.equal(options.headers['Content-Type'], undefined);
    if (++uploads === 1) return json({}, 401);
    assert.equal(options.headers.Authorization, 'Bearer renewed');
    return json({ id: 8 });
  });
  assert.deepEqual(await request('/workshops/7/images', { method: 'POST', authenticated: true, form }), { id: 8 });
  assert.equal(uploads, 2);
});
