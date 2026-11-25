import { useEffect, useState } from 'react';
import { Dashboard, Empty, Icon, Modal, QuickAction, SectionTitle, useStoredState } from './components.jsx';
import { AccountPanel } from './panels.jsx';
import { api } from './api.js';
import Vehicles from './Vehicles.jsx';
import './dashboard.css';

export const services = ['سرویس دوره‌ای', 'تعویض روغن', 'تعمیر موتور', 'برق خودرو'];
export const workshop = { name: 'تعمیرگاه نمونه مکامن', city: 'تهران', address: 'تهران — آدرس نمونه برای نمایش', services };
export const faNumber = value => Number(value).toLocaleString('fa-IR');
export const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };

export function SelectField({ name, label, children, value, defaultValue, onChange, required }) {
  return <div className="select-field"><select name={name} aria-label={label} value={value} defaultValue={defaultValue} onChange={onChange} required={required}>{children}</select><Icon name="chevron" /></div>;
}

export function Appointments({ appointments, onCancel, manager = false }) {
  return appointments.length ? <div className="panel-list">{appointments.map(item => <article key={item.id} className="panel-item"><h3>{item.service}</h3><p>{item.car} · {item.workshop}</p><p><time dateTime={`${item.date}T${item.time}`}>{new Date(`${item.date}T${item.time}`).toLocaleString('fa-IR', { dateStyle: 'medium', timeStyle: 'short' })}</time></p><span className="tag">ثبت‌شده</span>{!manager && <p><button className="danger-button" onClick={() => onCancel(item.id)}>لغو نوبت</button></p>}</article>)}</div> : <Empty icon="calendar">هنوز نوبتی ثبت نشده است.</Empty>;
}

export default function Customer() {
  const [modal, setModal] = useState(null);
  const [city, setCity] = useState('');
  const [service, setService] = useState('');
  const [query, setQuery] = useState('');
  const [cars, setCars] = useState([]);
  const [carsLoading, setCarsLoading] = useState(false);
  const [carsError, setCarsError] = useState('');
  const [carsAttempt, setCarsAttempt] = useState(0);
  const [appointments, setAppointments] = useStoredState('makamen.appointments', []);
  const [bookingError, setBookingError] = useState('');
  const next = [...appointments].filter(a => new Date(`${a.date}T${a.time}`) >= new Date()).sort((a, b) => `${a.date}${a.time}`.localeCompare(`${b.date}${b.time}`))[0];
  const found = (!city || city === workshop.city) && (!query || `${workshop.name} ${workshop.services.join(' ')}`.includes(query.trim()));

  useEffect(() => {
    if (!['cars', 'book'].includes(modal)) return;
    let current = true;
    setCarsLoading(true);
    setCarsError('');
    api.listVehicles()
      .then(data => { if (current) setCars(data); })
      .catch(failure => { if (current) { setCars([]); setCarsError(failure.message); } })
      .finally(() => { if (current) setCarsLoading(false); });
    return () => { current = false; };
  }, [modal, carsAttempt]);

  function action(id, search = '') {
    if (id === 'home') { setModal(null); return; }
    if (id === 'search') setQuery(search);
    setModal(id);
  }

  function book(event) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    if (new Date(`${data.date}T${data.time}`) <= new Date()) { setBookingError('لطفاً زمان آینده را انتخاب کنید.'); return; }
    if (appointments.some(a => a.date === data.date && a.time === data.time)) { setBookingError('برای این زمان قبلاً نوبت ثبت کرده‌اید.'); return; }
    setAppointments([...appointments, { ...data, id: crypto.randomUUID(), workshop: workshop.name }]);
    setBookingError('');
    setModal('appointments');
  }

  const titles = { search: 'جستجوی تعمیرگاه', book: 'رزرو نوبت', cars: 'خودروهای من', appointments: 'نوبت‌های من', history: 'سوابق خدمات', notifications: 'اعلان‌ها', profile: 'پروفایل' };
  return <Dashboard role="customer" active={['search', 'appointments', 'profile'].includes(modal) ? modal : 'home'} onAction={action}>
    <div className="customer">
      <section className="customer-discovery">
      <h1 className="customer-intro">بهترین خدمات را برای خودروی خود پیدا کنید.</h1>
      <p className="desktop-intro">تعمیرگاه مورد نظر را پیدا کنید و برای مراقبت از خودروی خود برنامه بریزید.</p>
      <form onSubmit={event => { event.preventDefault(); action('search'); }}>
        <div className="search-filters"><SelectField label="شهر" value={city} onChange={event => setCity(event.target.value)}><option value="">شهر</option>{['تهران', 'مشهد', 'اصفهان', 'شیراز'].map(item => <option key={item}>{item}</option>)}</SelectField><SelectField label="نوع خدمات" value={service} onChange={event => setService(event.target.value)}><option value="">نوع خدمات</option>{services.map(item => <option key={item}>{item}</option>)}</SelectField></div>
        <button className="primary search-submit" type="submit">جستجوی تعمیرگاه</button>
      </form>
      </section>
      <div className="customer-columns"><section>
      <SectionTitle>دسترسی سریع</SectionTitle>
      <div className="quick-grid"><QuickAction icon="calendar" onClick={() => { setBookingError(''); action('book'); }}>رزرو نوبت</QuickAction><QuickAction icon="car" onClick={() => action('cars')}>خودروهای من</QuickAction><QuickAction icon="calendar" onClick={() => action('appointments')}>نوبت‌های من</QuickAction><QuickAction icon="document" onClick={() => action('history')}>سوابق خدمات</QuickAction></div>
      </section><section>
      <SectionTitle>نوبت‌های پیش رو</SectionTitle>
      <article className="card appointment-preview"><div className="appointment-top"><h3>{next ? next.service : 'هنوز نوبتی ثبت نکرده‌اید'}</h3><span className="tag">{next ? 'ثبت‌شده' : 'بدون نوبت'}</span></div><div className="appointment-bottom"><p>{next ? new Date(`${next.date}T${next.time}`).toLocaleDateString('fa-IR', { month: 'long', day: 'numeric' }) + ' · ' + next.time : 'برای بررسی اولیه خودرو نوبت بگیرید.'}</p><button className="text-button" onClick={() => action(next ? 'appointments' : 'book')}>{next ? 'مشاهده نوبت' : 'رزرو نوبت'}</button></div></article>
      <SectionTitle>تعمیرگاه‌های پیشنهادی</SectionTitle>
      <article className="card recommendation"><div className="recommendation-art"><Icon name="wrench" /></div><div className="recommendation-copy"><h3>تعمیرگاه‌های نزدیک شما</h3><p>جستجو بر اساس شهر و نوع خدمت</p><button className="primary" onClick={() => action('search')}>مشاهده و رزرو</button></div></article>
      </section></div>
    </div>
    {modal && <Modal title={titles[modal]} onClose={() => setModal(null)} className={modal === 'cars' ? 'vehicles-modal' : ''}>
      {modal === 'search' && <><form className="form-stack" onSubmit={event => event.preventDefault()}><label>نام تعمیرگاه یا خدمت<input value={query} onChange={event => setQuery(event.target.value)} placeholder="جستجو..." /></label></form><div className="panel-list">{found ? <article className="panel-item"><h3>{workshop.name}</h3><p>{workshop.address}</p><p>{service || workshop.services.join('، ')}</p><button className="primary" onClick={() => { setBookingError(''); setModal('book'); }}>رزرو نوبت</button></article> : <Empty icon="search">تعمیرگاهی با این مشخصات پیدا نشد.</Empty>}</div></>}
      {modal === 'book' && <form className="form-stack" onSubmit={book}><label>تعمیرگاه<input value={workshop.name} readOnly /></label><label>خدمت<SelectField name="service" label="خدمت" defaultValue={service} required><option value="">انتخاب خدمت</option>{services.map(item => <option key={item}>{item}</option>)}</SelectField></label><label>خودرو{cars.length ? <select name="car" aria-label="خودرو" required>{cars.map(car => <option key={car.id}>{car.brand_name} {car.model_name} — {car.plate_number}</option>)}</select> : <input name="car" placeholder="مثلاً پژو ۲۰۶" required maxLength={70} />}</label>{carsLoading && <p role="status">در حال دریافت خودروها…</p>}{carsError && <div className="vehicle-error"><p className="error" role="alert">{carsError}</p><button type="button" className="secondary" onClick={() => setCarsAttempt(value => value + 1)}>دریافت دوباره خودروها</button></div>}<label>تاریخ<input type="date" name="date" min={today()} required /></label><label>ساعت<select name="time" aria-label="ساعت" required><option value="">انتخاب ساعت</option>{['08:00', '09:00', '10:00', '11:00', '14:00', '15:00', '16:00', '17:00'].map(t => <option key={t}>{t}</option>)}</select></label>{bookingError && <p className="error" role="alert">{bookingError}</p>}<button className="primary" disabled={carsLoading || !!carsError}>ثبت نوبت</button></form>}
      {modal === 'cars' && <Vehicles cars={cars} loading={carsLoading} error={carsError} onRetry={() => setCarsAttempt(value => value + 1)} onChange={setCars} />}
      {modal === 'appointments' && <Appointments appointments={appointments} onCancel={id => setAppointments(appointments.filter(a => a.id !== id))} />}
      {modal === 'history' && <Empty>هنوز خدمتی برای خودروهای شما ثبت نشده است.</Empty>}
      {modal === 'notifications' && <Empty icon="bell">اعلان جدیدی ندارید.</Empty>}
      {modal === 'profile' && <AccountPanel />}
    </Modal>}
  </Dashboard>;
}
