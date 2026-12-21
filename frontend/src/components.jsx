import { useEffect, useId, useRef, useState } from 'react';
import { useSession } from './session.jsx';

const paths = {
  user: <><circle cx="12" cy="7" r="3" /><path d="M5 21v-3a7 7 0 0 1 14 0v3" /></>,
  users: <><circle cx="9" cy="7" r="3" /><path d="M2 21v-3a7 7 0 0 1 14 0v3H2m14-17a3 3 0 0 1 0 6m3 4a6 6 0 0 1 3 5v2h-4" /></>,
  bell: <><path d="M5 16h14l-2-4V8a5 5 0 0 0-10 0v4zm5 4h4" /></>,
  shield: <><path d="m12 2 8 3v6c0 5-4 8-8 11-4-3-8-6-8-11V5z" /><path d="m8 11 3 3 5-6" /></>,
  search: <><circle cx="10" cy="10" r="7" /><path d="m15 15 7 7" /></>,
  home: <path d="m2 10 10-8 10 8v12h-7v-8H9v8H2z" />,
  calendar: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M7 2v6m10-6v6M3 11h18m-14 4h3m4 0h3m-10 3h3" /></>,
  calendarCheck: <><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M7 2v6m10-6v6M3 11h18m-14 5 3 3 6-6" /></>,
  car: <><path d="m4 10 2-6h12l2 6m-17 0h18v8H3zm2 8v3h3v-3m8 0v3h3v-3M6 14h2m8 0h2M4 7h16" /></>,
  document: <><rect x="5" y="3" width="14" height="19" rx="2" /><path d="M9 3V1h6v2m-6 5h6m-6 4h6m-6 4h4" /></>,
  wrench: <path d="M14 3a7 7 0 0 0-8 9L2 17a3 3 0 0 0 5 5l6-7a7 7 0 0 0 8-9l-5 4-3-3z" />,
  store: <><path d="M3 9h18l-2-6H5zm1 0v13h16V9m-12 13v-8h5v8m3-8h1M3 9v2a2 2 0 0 0 4 0 2 2 0 0 0 4 0 2 2 0 0 0 4 0 2 2 0 0 0 6 0V9" /></>,
  alert: <><path d="m12 2 11 19H1zM12 8v6m0 3v1" /></>,
  grid: <><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /></>,
  settings: <><circle cx="12" cy="12" r="4" /><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l3 3m10 10 3 3M4 20l3-3M17 7l3-3" /></>,
  pin: <><path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0" /><circle cx="12" cy="10" r="3" /></>,
  edit: <><path d="m15 3 6 6-12 12-7 1 1-7zM12 6l6 6" /></>,
  camera: <><path d="M3 6h5l2-3h4l2 3h5v15H3z" /><circle cx="12" cy="13" r="4" /></>,
  chevron: <path d="m6 9 6 6 6-6" />,
  close: <path d="m6 6 12 12M6 18 18 6" />,
  logout: <><path d="M10 3H3v18h7m-2-9h14m-5-5 5 5-5 5" /></>,
  plus: <path d="M12 4v16M4 12h16" />,
};

export function Icon({ name, className = '' }) {
  if (name === 'wrench') return <img aria-hidden="true" className={`icon wrench-icon ${className}`} src="/images/wrench-logo.webp" alt="" />;
  return <svg aria-hidden="true" className={`icon ${className}`} viewBox="0 0 24 24" fill={name === 'home' ? 'currentColor' : 'none'} stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round">{paths[name] || paths.document}</svg>;
}

export function Brand() {
  return <span className="brand-lockup"><span className="brand-mark"><img src="/images/wrench-logo.webp" alt="" /></span><span>مکامن</span></span>;
}

export function SectionTitle({ children, action }) {
  return <div className="section-heading"><h2>{children}</h2>{action}</div>;
}

export function QuickAction({ icon, children, onClick }) {
  return <button className="card quick-action" onClick={onClick}><span className="icon-circle"><Icon name={icon} /></span><span>{children}</span></button>;
}

export function Modal({ title, children, onClose, className = '' }) {
  const ref = useRef(null);
  const titleId = useId();
  useEffect(() => {
    const dialog = ref.current;
    const previous = document.activeElement;
    dialog.showModal();
    return () => { dialog.close(); previous?.focus(); };
  }, []);
  return <dialog className={`modal ${className}`} ref={ref} aria-labelledby={titleId} onCancel={event => { event.preventDefault(); onClose(); }} onClick={event => { if (event.target === ref.current) onClose(); }}>
    <div className="modal-heading"><h2 id={titleId}>{title}</h2><button type="button" className="icon-button" aria-label="بستن" onClick={onClose}><Icon name="close" /></button></div>
    {children}
  </dialog>;
}

export function Empty({ children, icon = 'document' }) {
  return <p className="empty"><Icon name={icon} />{children}</p>;
}

export function useStoredState(key, initial) {
  const { user } = useSession();
  const storageKey = `${key}.${user.id}`;
  const [state, setState] = useState(() => {
    try { return JSON.parse(localStorage.getItem(storageKey)) ?? initial; } catch { return initial; }
  });
  useEffect(() => {
    try { localStorage.setItem(storageKey, JSON.stringify(state)); } catch { /* Storage can be unavailable in private browsing. */ }
  }, [storageKey, state]);
  return [state, setState];
}

export function Dashboard({ role, active = 'home', onAction, unreadCount = 0, children }) {
  const { user } = useSession();
  const admin = role === 'admin';
  const tabs = admin
    ? [['home', 'grid', 'داشبورد'], ['users', 'users', 'کاربران'], ['workshops', 'store', 'تعمیرگاه‌ها'], ['management', 'settings', 'مدیریت']]
    : role === 'manager'
      ? [['home', 'home', 'خانه'], ['appointments', 'calendarCheck', 'نوبت‌ها'], ['services', 'wrench', 'خدمات'], ['profile', 'user', 'پروفایل']]
      : [['home', 'home', 'خانه'], ['search', 'search', 'جستجو'], ['appointments', 'calendar', 'نوبت‌ها'], ['profile', 'user', 'پروفایل']];
  return <main className={`phone dashboard ${role}`}>
    <header className="dashboard-header">
      <a className="brand" href={`/${role}`} aria-label="مکامن، خانه"><Brand /></a>
      <div className="dashboard-heading"><strong>به مکامن خوش آمدید</strong></div>
      {!admin && <form className="header-search" onSubmit={event => { event.preventDefault(); onAction('search', new FormData(event.currentTarget).get('query')); }}><Icon name="search" /><input name="query" aria-label="جستجو" placeholder={role === 'customer' ? 'جستجوی تعمیرگاه یا خدمات...' : 'جستجو...'} /></form>}
      <button className="icon-button notification-button" aria-label={unreadCount > 0 ? `اعلان‌ها (${unreadCount} خوانده‌نشده)` : 'اعلان‌ها'} onClick={() => onAction('notifications')}>
        <Icon name="bell" />
        {unreadCount > 0 && <span className="notification-badge">{unreadCount > 99 ? '۹۹+' : unreadCount.toLocaleString('fa-IR')}</span>}
      </button>
      <button className="icon-button" aria-label={admin ? 'حساب مدیر' : 'پروفایل'} onClick={() => onAction('profile')}><Icon name={admin ? 'shield' : 'user'} /></button>
    </header>
    <div className="dashboard-content">{children}</div>
    <nav className="bottom-nav" aria-label="منوی اصلی">
      <div className="sidebar-heading"><a className="brand" href={`/${role}`}><Brand /></a></div>
      <div className="nav-items">{tabs.map(([id, icon, label]) => <button key={id} onClick={() => onAction(id)} aria-current={active === id ? 'page' : undefined}><Icon name={icon} /><span>{label}</span></button>)}</div>
      <div className="sidebar-account"><span className="icon-circle"><Icon name="user" /></span><strong>{user.first_name} {user.last_name}</strong><button onClick={() => onAction('profile')}>مشاهده حساب کاربری</button></div>
    </nav>
  </main>;
}
