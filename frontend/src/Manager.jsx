import { useState } from 'react';
import { Dashboard, Empty, Icon, Modal, QuickAction, SectionTitle, useStoredState } from './components.jsx';
import { AccountPanel } from './panels.jsx';
import { Appointments, faNumber, services, today } from './Customer.jsx';
import ScheduleForm from './ScheduleForm.jsx';
import { savedSlots, scheduleError } from './schedule.js';

export default function Manager() {
  const [modal, setModal] = useState(null);
  const [info, setInfo] = useStoredState('makamen.workshop', { name: '', phone: '', description: '', city: '', address: '', capacity: 0, services: [], days: [], slots: [], photo: '' });
  const [appointments] = useStoredState('makamen.appointments', []);
  const [error, setError] = useState('');
  const [query, setQuery] = useState('');
  const progress = [Boolean(info.name && info.phone), Boolean(info.city && info.address), Boolean(info.services.length), !scheduleError(info.days, savedSlots(info))].filter(Boolean).length * 25;
  const todaysAppointments = appointments.filter(a => a.date === today());
  const titles = { information: 'اطلاعات تعمیرگاه', schedule: 'برنامه کاری', services: 'تخصص‌ها و خدمات', location: 'آدرس و موقعیت', capacity: 'ظرفیت و زمان‌های پذیرش', photos: 'تصاویر تعمیرگاه', appointments: 'نوبت‌های تعمیرگاه', settings: 'تنظیمات تعمیرگاه', profile: 'پروفایل', notifications: 'اعلان‌ها', search: 'جستجو' };
  function action(id, search = '') { setError(''); if (id === 'search') setQuery(search); setModal(id === 'home' ? null : id); }
  function save(event, keys) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const update = Object.fromEntries(keys.map(key => [key, form.get(key).trim()]));
    if ('phone' in update && !/^(09\d{9}|\+989\d{9})$/.test(update.phone)) { setError('شماره تماس را با فرمت 09123456789 وارد کنید.'); return; }
    setInfo({ ...info, ...update });
    setModal(null);
  }
  function upload(event) {
    const file = event.target.files[0];
    if (!file) return;
    if (!['image/png', 'image/jpeg', 'image/webp'].includes(file.type) || file.size > 1024 * 1024) { setError('یک تصویر PNG، JPEG یا WebP با حجم حداکثر یک مگابایت انتخاب کنید.'); return; }
    const reader = new FileReader();
    reader.onload = () => { setInfo({ ...info, photo: reader.result }); setError(''); };
    reader.onerror = () => setError('خواندن تصویر انجام نشد. دوباره تلاش کنید.');
    reader.readAsDataURL(file);
  }

  return <Dashboard role="manager" active={['appointments', 'services', 'profile'].includes(modal) ? modal : 'home'} onAction={action}>
    <div className="manager">
      <section className="workshop-banner"><div className="workshop-banner-top"><h1>{info.name || 'تعمیرگاه من'}</h1><span className="status">{progress === 100 ? 'تکمیل‌شده' : 'در حال تکمیل'}</span></div><p>با تکمیل مشخصات، تعمیرگاه شما برای مشتریان قابل نمایش خواهد بود.</p><progress aria-label="میزان تکمیل اطلاعات" value={progress} max="100" /><div className="progress-label"><span>میزان تکمیل اطلاعات</span><span>{faNumber(progress)}٪</span></div><button onClick={() => action('information')}>تکمیل اطلاعات تعمیرگاه ←</button></section>
      <SectionTitle>نمای کلی تعمیرگاه</SectionTitle>
      <div className="manager-stats">{[[todaysAppointments.length, 'نوبت‌های امروز'], [info.services.length, 'خدمات ثبت‌شده'], [info.capacity, 'ظرفیت هر بازه']].map(([value, label]) => <article key={label} className="card stat"><strong>{faNumber(value)}</strong><span>{label}</span></article>)}</div>
      <SectionTitle>دسترسی سریع</SectionTitle>
      <div className="quick-grid"><QuickAction icon="edit" onClick={() => action('information')}>اطلاعات تعمیرگاه</QuickAction><QuickAction icon="calendarCheck" onClick={() => action('schedule')}>برنامه کاری</QuickAction><QuickAction icon="wrench" onClick={() => action('services')}>تخصص‌ها و خدمات</QuickAction><QuickAction icon="pin" onClick={() => action('location')}>آدرس و موقعیت</QuickAction></div>
      <SectionTitle action={<button className="text-button" onClick={() => action('settings')}>مشاهده همه</button>}>تنظیمات تعمیرگاه</SectionTitle>
      <article className="card settings-row"><span className="icon-circle"><Icon name="camera" /></span><div><h3>تصاویر تعمیرگاه</h3><p>برای معرفی بهتر، تصاویر تعمیرگاه را اضافه کنید.</p></div><button className="text-button" onClick={() => action('photos')}>{info.photo ? 'ویرایش' : 'افزودن'} ›</button></article>
      <article className="card settings-row"><span className="icon-circle"><Icon name="calendar" /></span><div><h3>ظرفیت و زمان‌های پذیرش</h3><p>تعداد پذیرش در هر بازه زمانی را مشخص کنید.</p></div><button className="text-button" onClick={() => action('capacity')}>تنظیم ›</button></article>
      <SectionTitle action={<button className="text-button" onClick={() => action('appointments')}>مشاهده همه</button>}>نوبت‌های امروز</SectionTitle>
      {todaysAppointments.length ? <Appointments appointments={todaysAppointments} manager /> : <Empty icon="calendar">برای امروز نوبتی ثبت نشده است.</Empty>}
    </div>
    {modal && <Modal title={titles[modal]} onClose={() => setModal(null)}>
      {modal === 'information' && <form className="form-stack" onSubmit={event => save(event, ['name', 'phone', 'description'])}><label>نام تعمیرگاه<input name="name" defaultValue={info.name} required maxLength={70} /></label><label>شماره تماس<input name="phone" type="tel" defaultValue={info.phone} required maxLength={13} /></label><label>توضیحات<textarea name="description" defaultValue={info.description} maxLength={500} /></label>{error && <p className="error" role="alert">{error}</p>}<button className="primary">ذخیره اطلاعات</button></form>}
      {modal === 'location' && <form className="form-stack" onSubmit={event => save(event, ['city', 'address'])}><label>شهر<select name="city" aria-label="شهر" defaultValue={info.city} required><option value="">انتخاب شهر</option>{['تهران', 'مشهد', 'اصفهان', 'شیراز'].map(city => <option key={city}>{city}</option>)}</select></label><label>آدرس<textarea name="address" defaultValue={info.address} required maxLength={300} /></label><button className="primary">ذخیره آدرس</button></form>}
      {modal === 'services' && <form className="form-stack" onSubmit={event => { event.preventDefault(); setInfo({ ...info, services: new FormData(event.currentTarget).getAll('services') }); setModal(null); }}>{services.map(service => <label className="check" key={service}><input type="checkbox" name="services" value={service} defaultChecked={info.services.includes(service)} />{service}</label>)}<button className="primary">ذخیره خدمات</button></form>}
      {modal === 'schedule' && <ScheduleForm info={info} onSave={schedule => { const { start, end, ...details } = info; setInfo({ ...details, ...schedule }); setModal(null); }} />}
      {modal === 'capacity' && <form className="form-stack" onSubmit={event => { event.preventDefault(); setInfo({ ...info, capacity: Number(new FormData(event.currentTarget).get('capacity')) }); setModal(null); }}><label>تعداد پذیرش در هر بازه<input name="capacity" type="number" min="1" max="50" defaultValue={info.capacity || 1} required /></label><button className="primary">ذخیره ظرفیت</button></form>}
      {modal === 'photos' && <div className="form-stack">{info.photo && <><img className="photo-preview" src={info.photo} alt="تصویر تعمیرگاه" /><button className="danger-button" onClick={() => setInfo({ ...info, photo: '' })}>حذف تصویر</button></>}<label>افزودن تصویر<input type="file" accept="image/png,image/jpeg,image/webp" onChange={upload} /><small className="muted">PNG، JPEG یا WebP؛ حداکثر یک مگابایت</small></label>{error && <p className="error" role="alert">{error}</p>}</div>}
      {modal === 'settings' && <div className="form-stack"><button className="secondary" onClick={() => action('photos')}>تصاویر تعمیرگاه</button><button className="secondary" onClick={() => action('capacity')}>ظرفیت و زمان‌های پذیرش</button></div>}
      {modal === 'appointments' && <Appointments appointments={appointments} manager />}
      {modal === 'notifications' && <Empty icon="bell">اعلان جدیدی ندارید.</Empty>}
      {modal === 'profile' && <AccountPanel />}
      {modal === 'search' && <><form className="form-stack" onSubmit={event => event.preventDefault()}><label>جستجو در نوبت‌ها<input value={query} onChange={event => setQuery(event.target.value)} /></label></form><Appointments appointments={appointments.filter(a => `${a.car} ${a.service}`.includes(query))} manager /></>}
    </Modal>}
  </Dashboard>;
}
