import assert from 'node:assert/strict';
import { after, before, test } from 'node:test';
import { createElement } from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { createServer } from 'vite';

let vite;
before(async () => {
  vite = await createServer({
    appType: 'custom',
    server: { middlewareMode: true, hmr: false },
    optimizeDeps: { noDiscovery: true, include: [] },
  });
});
after(async () => { await vite?.close(); });

test('workshop photos show the selected cover, gallery and upload control', async () => {
  const { default: Photos } = await vite.ssrLoadModule('/src/manager/WorkshopPhotos.tsx');
  const selected = { id: 7, name: 'نمونه', images: [{ id: 3, url: '/cover.jpg', is_cover: true }] };
  const markup = renderToStaticMarkup(createElement(Photos, { selected }));
  assert.match(markup, /src="\/cover.jpg" alt="کاور تعمیرگاه"/);
  assert.match(markup, /aria-label="حذف تصویر"/);
  assert.match(markup, /type="file"/);
  const empty = renderToStaticMarkup(createElement(Photos, { selected: { ...selected, images: [] } }));
  assert.match(empty, /class="photo-placeholder"/);
  assert.doesNotMatch(empty, /aria-label="حذف تصویر"/);
});

test('admin account creation renders name, phone and password fields', async () => {
  const { default: AdminsPanel } = await vite.ssrLoadModule('/src/admin/AdminsPanel.jsx');
  const markup = renderToStaticMarkup(createElement(AdminsPanel));
  for (const field of ['firstName', 'lastName', 'phone', 'password']) {
    assert.ok(markup.includes(`name="${field}"`), field);
  }
  assert.match(markup, /type="submit"/);
});
