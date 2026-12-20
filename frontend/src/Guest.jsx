import { useState } from 'react';
import WorkshopBrowser, { useWorkshopFilters, WorkshopFilters } from './WorkshopBrowser.jsx';
import { Brand, Icon, Modal } from './components.jsx';
import './dashboard.css';
import './guest.css';

export default function Guest({ navigate }) {
  const filters = useWorkshopFilters();
  const [browse, setBrowse] = useState('');
  const login = () => navigate('/login');
  const signup = () => navigate('/signup');

  return <main className="phone dashboard customer guest">
    {browse && <Modal title={browse === 'suggest' ? 'تعمیرگاه‌های پیشنهادی' : 'تعمیرگاه‌ها'} onClose={() => setBrowse('')}>
      <WorkshopBrowser filters={filters} suggestions={browse === 'suggest'} onBook={login} />
    </Modal>}
    <header className="dashboard-header">
      <a className="brand" href="/" onClick={event => { event.preventDefault(); login(); }} aria-label="مکامن">
        <Brand />
      </a>
      <div className="dashboard-heading"><strong>به مکامن خوش آمدید</strong></div>
    </header>
    <div className="dashboard-content guest-content">
      <section className="customer-discovery guest-hero">
        <h1 className="customer-intro">بهترین خدمات را برای خودروی خود پیدا کنید.</h1>
        <p className="desktop-intro">تعمیرگاه‌های اطراف را جستجو کنید و برای خودرویتان نوبت بگیرید.</p>
        <WorkshopFilters {...filters} />
        {filters.error && <button className="text-button" onClick={filters.retry}>دریافت دوبارهٔ شهر و خدمت</button>}
        <div className="guest-browse">
          <button className="primary search-submit" onClick={() => setBrowse('all')}>جستجوی تعمیرگاه</button>
          <button className="secondary" onClick={() => setBrowse('suggest')}>تعمیرگاه‌های پیشنهادی</button>
        </div>
      </section>
      <section className="guest-shortcuts">
        <SectionHeading>دسترسی سریع</SectionHeading>
        <div className="quick-grid">
          <GuestAction icon="calendar" onClick={login}>رزرو نوبت</GuestAction>
          <GuestAction icon="car" onClick={login}>خودروهای من</GuestAction>
          <GuestAction icon="calendarCheck" onClick={login}>نوبت‌های من</GuestAction>
          <GuestAction icon="document" onClick={login}>سوابق خدمات</GuestAction>
        </div>
      </section>
      <section className="guest-signup-card">
        <div><h2>برای شروع آماده‌اید؟</h2><p>برای رزرو نوبت و مدیریت خدمات خودرو وارد حساب شوید.</p></div>
        <div className="guest-auth-actions"><button className="secondary" onClick={login}>ورود</button><button className="primary" onClick={signup}>ثبت‌نام</button></div>
      </section>
    </div>
    <nav className="bottom-nav" aria-label="منوی اصلی">
      <div className="sidebar-heading"><a className="brand" href="/" onClick={event => { event.preventDefault(); login(); }}><Brand /></a></div>
      <div className="nav-items">
        {[["home", "home", "خانه"], ["search", "search", "جستجو"], ["appointments", "calendar", "نوبت‌ها"], ["profile", "user", "پروفایل"]].map(([key, icon, label]) => <button key={key} onClick={key === 'search' ? () => setBrowse('all') : key === 'home' ? () => setBrowse('') : login}><Icon name={icon} /><span>{label}</span></button>)}
      </div>
      <div className="sidebar-account"><span className="icon-circle"><Icon name="user" /></span><strong>کاربر مهمان</strong><button onClick={signup}>ایجاد حساب کاربری</button></div>
    </nav>
  </main>;
}

function SectionHeading({ children }) {
  return <div className="section-heading"><h2>{children}</h2></div>;
}

function GuestAction({ icon, children, onClick }) {
  return <button className="card quick-action" onClick={onClick}><span className="icon-circle"><Icon name={icon} /></span><span>{children}</span></button>;
}
