import { useState } from 'react';
import { Dashboard, Empty, Icon, Modal, QuickAction, SectionTitle, useStoredState } from './components.jsx';
import { AccountPanel } from './panels.jsx';
import { faNumber, services } from './Customer.jsx';
import { useSession } from './session.jsx';

export default function Admin() {
  const [modal, setModal] = useState(null);
  const [admins, setAdmins] = useState([]);
  const [adminMessage, setAdminMessage] = useState('');
  const [info] = useStoredState('makamen.workshop', null);
  const [approved, setApproved] = useStoredState('makamen.workshop-approved', false);
  const { user } = useSession();
  const profile = user ? { name: `${user.first_name} ${user.last_name}`, phone: user.phone } : null;
  const hasWorkshop = Boolean(info?.name);
  const titles = { users: 'مدیریت کاربران', workshops: 'مدیریت تعمیرگاه‌ها', services: 'خدمات و تخصص‌ها', reports: 'گزارش نظرات', management: 'مدیریت سامانه', admins: 'افزودن ادمین جدید', notifications: 'اعلان‌ها', profile: 'حساب مدیر' };
  const stats = [[profile ? 1 : 0, 'کل کاربران', 'users'], [hasWorkshop && approved ? 1 : 0, 'تعمیرگاه‌های فعال', 'store'], [0, 'گزارش‌های بررسی‌نشده', 'alert'], [hasWorkshop && !approved ? 1 : 0, 'درخواست‌های در انتظار', 'document']];
  function action(id) { setModal(id === 'home' ? null : id); }
  return <Dashboard role="admin" active={['users', 'workshops', 'management'].includes(modal) ? modal : 'home'} onAction={action}>
    <section className="management-banner"><div><h1>مدیریت یکپارچه مکامن</h1><p>کاربران، مراکز خدماتی و گزارش‌ها را در یک محیط مدیریت کنید.</p></div><span className="icon-circle"><Icon name="shield" /></span></section>
    <SectionTitle>نمای کلی سامانه</SectionTitle>
    <div className="stats-grid">{stats.map(([count, label, icon]) => <article className="card stat" key={label}><div className="stat-label"><span>{label}</span><span className="icon-circle"><Icon name={icon} /></span></div><strong>{faNumber(count)}</strong></article>)}</div>
    <SectionTitle>دسترسی سریع</SectionTitle>
    <div className="quick-grid"><QuickAction icon="users" onClick={() => action('users')}>مدیریت کاربران</QuickAction><QuickAction icon="store" onClick={() => action('workshops')}>مدیریت تعمیرگاه‌ها</QuickAction><QuickAction icon="wrench" onClick={() => action('services')}>خدمات و تخصص‌ها</QuickAction><QuickAction icon="alert" onClick={() => action('reports')}>گزارش نظرات</QuickAction><QuickAction icon="plus" onClick={() => { setAdminMessage(''); action('admins'); }}>افزودن ادمین جدید</QuickAction></div>
    <SectionTitle>نیازمند رسیدگی</SectionTitle>
    <article className="card review-card"><span className="icon-circle"><Icon name="alert" /></span><div><h3>۰ گزارش نظر جدید</h3><p>بررسی نظرات گزارش‌شده کاربران</p></div><button className="secondary" onClick={() => action('reports')}>بررسی</button></article>
    {modal && <Modal title={titles[modal]} onClose={() => setModal(null)}>
      {modal === 'users' && (profile ? <article className="panel-item"><h3>{profile.name}</h3><p>{profile.phone}</p><span className="tag">حساب فعلی</span></article> : <Empty icon="users">هنوز کاربری ثبت نشده است.</Empty>)}
      {modal === 'workshops' && (hasWorkshop ? <article className="panel-item"><h3>{info.name}</h3><p>{info.city} · {info.address || 'آدرس ثبت نشده است'}</p><p>{info.phone}</p><span className="tag">{approved ? 'فعال' : 'در انتظار بررسی'}</span><p><button className={approved ? 'danger-button' : 'primary'} onClick={() => setApproved(!approved)}>{approved ? 'غیرفعال کردن' : 'تأیید تعمیرگاه'}</button></p></article> : <Empty icon="store">هنوز تعمیرگاهی ثبت نشده است.</Empty>)}
      {modal === 'services' && <div className="panel-list">{services.map(service => <article key={service} className="panel-item"><h3>{service}</h3></article>)}</div>}
      {modal === 'reports' && <Empty icon="shield">گزارش بررسی‌نشده‌ای وجود ندارد.</Empty>}
      {modal === 'notifications' && <Empty icon="bell">اعلان جدیدی ندارید.</Empty>}
      {modal === 'profile' && <AccountPanel />}
      {modal === 'management' && <div className="form-stack"><button className="secondary" onClick={() => action('services')}>خدمات و تخصص‌ها</button><button className="secondary" onClick={() => action('reports')}>گزارش نظرات</button><button className="secondary" onClick={() => { setAdminMessage(''); action('admins'); }}>افزودن ادمین جدید</button></div>}
      {modal === 'admins' && <>
        <form className="form-stack" onSubmit={event => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          const admin = { name: `${form.get('firstName').trim()} ${form.get('lastName').trim()}`, phone: form.get('phone').trim() };
          if (admins.some(item => item.phone === admin.phone)) {
            setAdminMessage('این شماره در فهرست فعلی وجود دارد.');
            return;
          }
          setAdmins(current => [...current, admin]);
          setAdminMessage('ادمین جدید به فهرست همین صفحه اضافه شد.');
          event.currentTarget.reset();
        }}>
          <label>نام<input name="firstName" autoComplete="given-name" required /></label>
          <label>نام خانوادگی<input name="lastName" autoComplete="family-name" required /></label>
          <label>شماره تلفن<input name="phone" type="tel" inputMode="tel" autoComplete="tel" required /></label>
          <label>رمز عبور<input name="password" type="password" autoComplete="new-password" minLength={8} required /></label>
          <button className="primary" type="submit">افزودن ادمین جدید</button>
        </form>
        {adminMessage && <p className="modal-copy" role="status">{adminMessage}</p>}
        {admins.length > 0 && <div className="panel-list">{admins.map(admin => <article className="panel-item" key={admin.phone}><h3>{admin.name}</h3><p>{admin.phone}</p><span className="tag">افزوده‌شده در این صفحه</span></article>)}</div>}
      </>}
    </Modal>}
  </Dashboard>;
}
