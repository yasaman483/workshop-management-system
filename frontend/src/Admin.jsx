import { useState, useEffect, useCallback, useMemo } from 'react';
import { Icon, SectionTitle, Modal, Dashboard, QuickAction } from './components.jsx';
import { AccountPanel } from './panels.jsx';
import { api } from './api.js';
import { faNumber } from './utils/formatters.js';
import { useSession } from './session.jsx';

import Notifications, { useNotifications } from './notifications.jsx';
import UsersPanel from './admin/UsersPanel.jsx';
import WorkshopsPanel from './admin/WorkshopsPanel.jsx';
import CategoriesPanel from './admin/CategoriesPanel.jsx';
import ReportsPanel from './admin/ReportsPanel.jsx';
import AdminsPanel from './admin/AdminsPanel.jsx';
import './dashboard.css';

const titles = {
  users: 'مدیریت کاربران',
  reports: 'رسیدگی به گزارش نظرات',
  workshops: 'مدیریت تعمیرگاه‌ها',
  categories: 'دسته‌بندی و تخصص‌ها',
  management: 'مدیریت سامانه',
  admins: 'افزودن ادمین جدید',
  notifications: 'اعلان‌ها',
  profile: 'حساب مدیر',
};
export default function Admin() {
  const notifications = useNotifications();
  const [modal, setModal] = useState(null);
  const [counts, setCounts] = useState({ users: 0, activeWorkshops: 0, activeSpecialties: 0, createdAdmins: 0 });
  const { user } = useSession();

  const loadCounts = useCallback(() => {
    let cancelled = false;
    api.adminUsers({ page: 1, page_size: 1 }).then(data => {
      if (!cancelled) setCounts(current => ({ ...current, users: data.total }));
    }).catch(() => {});
    api.listWorkshops().then(items => {
      if (!cancelled) setCounts(current => ({ ...current, activeWorkshops: items.length }));
    }).catch(() => {});
    api.adminSpecialties({ isActive: true }).then(items => {
      if (!cancelled) setCounts(current => ({ ...current, activeSpecialties: items.length }));
    }).catch(() => {});
    return () => { cancelled = true; };
  }, []);

  useEffect(() => loadCounts(), [loadCounts]);

  const stats = useMemo(() => [
    [counts.users, 'کل کاربران', 'users'],
    [counts.activeWorkshops, 'تعمیرگاه‌های فعال', 'store'],
    [counts.activeSpecialties, 'تخصص‌های فعال', 'wrench'],
    [counts.createdAdmins, 'ادمین‌های جدید این نشست', 'shield'],
  ], [counts]);

  function action(id) { setModal(id === 'home' ? null : id); }
  function closeModal() { setModal(null); loadCounts(); }

  return <Dashboard role="admin" unreadCount={notifications.unreadCount} active={['users', 'workshops', 'management'].includes(modal) ? modal : 'home'} onAction={action}>
    <section className="management-banner"><div><h1>مدیریت یکپارچه مکامن</h1><p>کاربران، مراکز خدماتی و دسته‌بندی‌ها را در یک محیط مدیریت کنید.</p></div><span className="icon-circle"><Icon name="shield" /></span></section>
    <SectionTitle>نمای کلی سامانه</SectionTitle>
    <div className="stats-grid">{stats.map(([count, label, icon]) => <article className="card stat" key={label}><div className="stat-label"><span>{label}</span><span className="icon-circle"><Icon name={icon} /></span></div><strong>{faNumber(count)}</strong></article>)}</div>
    <SectionTitle>دسترسی سریع</SectionTitle>
    <div className="quick-grid">
      <QuickAction icon="users" onClick={() => action('users')}>مدیریت کاربران</QuickAction>
      <QuickAction icon="store" onClick={() => action('workshops')}>مدیریت تعمیرگاه‌ها</QuickAction>
      <QuickAction icon="wrench" onClick={() => action('categories')}>دسته‌بندی و تخصص‌ها</QuickAction>
      <QuickAction icon="plus" onClick={() => action('admins')}>افزودن ادمین جدید</QuickAction>
    </div>
    <SectionTitle>نیازمند رسیدگی</SectionTitle>
    <article className="card review-card"><span className="icon-circle"><Icon name="document" /></span>
      <div><h3>گزارش نظرات</h3><p>بررسی نظرات گزارش‌شده دربارهٔ تعمیرگاه‌ها و مالکان خودرو</p></div>
      <button className="secondary" onClick={() => action('reports')}>بررسی</button>
    </article>
    <article className="card review-card"><span className="icon-circle"><Icon name="alert" /></span><div><h3>{faNumber(counts.users)} کاربر ثبت‌شده</h3><p>فعال یا غیرفعال کردن حساب‌ها و بررسی دسترسی‌ها</p></div><button className="secondary" onClick={() => action('users')}>بررسی</button></article>
    {modal && <Modal title={titles[modal]} onClose={closeModal}>
      {modal === 'users' && <UsersPanel currentUserId={user.id} />}
      {modal === 'workshops' && <WorkshopsPanel />}
      {modal === 'categories' && <CategoriesPanel />}
      {modal === 'notifications' && <Notifications source={notifications} />}
      {modal === 'reports' && <ReportsPanel />}
      {modal === 'profile' && <AccountPanel />}
      {modal === 'management' && <div className="form-stack">
        <button className="secondary" onClick={() => action('reports')}>گزارش نظرات</button>
        <button className="secondary" onClick={() => action('categories')}>دسته‌بندی و تخصص‌ها</button>
        <button className="secondary" onClick={() => action('workshops')}>مدیریت تعمیرگاه‌ها</button>
        <button className="secondary" onClick={() => action('admins')}>افزودن ادمین جدید</button>
      </div>}
      {modal === 'admins' && <AdminsPanel onCreated={() => setCounts(current => ({ ...current, createdAdmins: current.createdAdmins + 1 }))} />}
    </Modal>}
  </Dashboard>;
}
