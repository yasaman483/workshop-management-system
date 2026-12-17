import { useEffect, useState } from 'react';
import { Dashboard, Empty, Icon, Modal, QuickAction, SectionTitle } from './components.jsx';
import { AccountPanel } from './panels.jsx';
import { api } from './api.js';
import { addDateDays, formatJalaliDate, formatJalaliInput, gregorianToday, parseJalaliDate } from './dates.js';
import SearchPicker from './SearchPicker.jsx';
import { plateLabel } from './vehicles.js';
import Vehicles from './Vehicles.jsx';
import Notifications, { useNotifications } from './notifications.jsx';
import WorkshopReviews, { ReviewForm } from './reviews.jsx';
import './dashboard.css';

export const services = ['سرویس دوره‌ای', 'تعویض روغن', 'تعمیر موتور', 'برق خودرو'];
export const faNumber = value => Number(value).toLocaleString('fa-IR');
export const today = gregorianToday;

export function SelectField({ name, label, children, value, defaultValue, onChange, required, disabled }) {
  return <div className="select-field"><select name={name} aria-label={label} value={value} defaultValue={defaultValue} onChange={onChange} required={required} disabled={disabled}>{children}</select><Icon name="chevron" /></div>;
}

const appointmentStatus = { BOOKED: 'رزروشده', ATTENDED: 'انجام‌شده', CANCELLED: 'لغوشده', NO_SHOW: 'عدم مراجعه' };

function appointmentTime(item) {
  return `${formatJalaliDate(item.slot_date)}، ${item.start_time.slice(0, 5)}`;
}

function isFutureSlot(slot) {
  if (slot.slot_date !== today()) return slot.slot_date > today();
  const nowInTehran = new Intl.DateTimeFormat('en-GB', { timeZone: 'Asia/Tehran', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).format(new Date());
  return slot.start_time.slice(0, 5) > nowInTehran;
}

export function Appointments({ appointments, onCancel, onReschedule, onRetry, onReview, loading = false, error = '', cancelingId = null }) {
  if (loading) return <p role="status">در حال دریافت نوبت‌ها…</p>;
  if (error) return <div className="vehicle-error"><p className="error" role="alert">{error}</p><button className="secondary" onClick={onRetry}>دریافت دوبارهٔ نوبت‌ها</button></div>;
  return appointments.length ? <div className="panel-list">{appointments.map(item => <article key={item.id} className="panel-item">
    <h3>{item.shop_name || `تعمیرگاه ${item.shop_id}`}</h3>
    <p>{item.vehicle ? `${item.vehicle.brand_name} ${item.vehicle.model_name} · ${plateLabel(item.vehicle.plate_number)}` : `خودرو ${item.vehicle_id}`}</p>
    {item.slot_date && <p><time dateTime={`${item.slot_date}T${item.start_time}`}>{appointmentTime(item)} تا {item.end_time?.slice(0, 5)}</time></p>}
    {item.customer_note && <p>{item.customer_note}</p>}
    <span className="tag">{appointmentStatus[item.status] || item.status}</span>
    {item.status === 'BOOKED' && <p className="vehicle-actions"><button className="secondary" disabled={cancelingId === item.id} onClick={() => onReschedule(item)}>تغییر زمان</button><button className="danger-button" disabled={cancelingId === item.id} onClick={() => onCancel(item.id)}>{cancelingId === item.id ? 'در حال لغو…' : 'لغو نوبت'}</button></p>}
    {item.status === 'ATTENDED' && <p className="vehicle-actions"><button className="secondary" onClick={() => onReview?.(item)}>ثبت نظر و امتیاز</button></p>}
  </article>)}</div> : <Empty icon="calendar">هنوز نوبتی ثبت نشده است.</Empty>;
}

export default function Customer() {
  const [modal, setModal] = useState(null);
  const [city, setCity] = useState('');
  const [service, setService] = useState('');
  const [query, setQuery] = useState('');
  const [cities, setCities] = useState([]);
  const [specialties, setSpecialties] = useState([]);
  const [referenceLoading, setReferenceLoading] = useState(true);
  const [referenceError, setReferenceError] = useState('');
  const [referenceAttempt, setReferenceAttempt] = useState(0);
  const [searchWorkshops, setSearchWorkshops] = useState([]);
  const [searchLoading, setSearchLoading] = useState(false);
  const [searchError, setSearchError] = useState('');
  const [searchAttempt, setSearchAttempt] = useState(0);
  const [cars, setCars] = useState([]);
  const [carsLoading, setCarsLoading] = useState(true);
  const [carsError, setCarsError] = useState('');
  const [carsAttempt, setCarsAttempt] = useState(0);
  const [appointments, setAppointments] = useState([]);
  const [appointmentsLoading, setAppointmentsLoading] = useState(false);
  const [appointmentsError, setAppointmentsError] = useState('');
  const [bookingError, setBookingError] = useState('');
  const [savingBooking, setSavingBooking] = useState(false);
  const [cancelingAppointment, setCancelingAppointment] = useState(null);
  const [reschedulingId, setReschedulingId] = useState(null);
  const [workshops, setWorkshops] = useState([]);
  const [workshopsLoading, setWorkshopsLoading] = useState(false);
  const [workshopsError, setWorkshopsError] = useState('');
  const [workshopAttempt, setWorkshopAttempt] = useState(0);
  const [selectedWorkshopId, setSelectedWorkshopId] = useState('');
  const [selectedVehicleId, setSelectedVehicleId] = useState('');
  const [selectedDate, setSelectedDate] = useState('');
  const [dateInput, setDateInput] = useState('');
  const [calendarSlots, setCalendarSlots] = useState([]);
  const [calendarLoading, setCalendarLoading] = useState(false);
  const [calendarError, setCalendarError] = useState('');
  const [availabilityAttempt, setAvailabilityAttempt] = useState(0);
  const [availabilityRange, setAvailabilityRange] = useState({ from: '', to: '' });
  const [availableSlots, setAvailableSlots] = useState([]);
  const [slotsLoading, setSlotsLoading] = useState(false);
  const [slotsError, setSlotsError] = useState('');
  const [selectedSlotId, setSelectedSlotId] = useState('');
  const [reviewTarget, setReviewTarget] = useState(null);
  const [reviewNotice, setReviewNotice] = useState('');
  const [reviewsWorkshopId, setReviewsWorkshopId] = useState(null);
  const notifications = useNotifications(modal === null || modal === 'notifications');
  const cityOptions = cities.map(item => ({ value: String(item.id), label: item.name }));
  const specialtyOptions = specialties.map(item => ({ value: String(item.id), label: item.name }));
  const next = [...appointments].filter(item => item.status === 'BOOKED' && item.slot_date && isFutureSlot(item)).sort((a, b) => `${a.slot_date}${a.start_time}`.localeCompare(`${b.slot_date}${b.start_time}`))[0];
  const displaySlots = availableSlots.filter(isFutureSlot);
  const futureSlots = displaySlots.filter(slot => slot.availability === 'OPEN');
  const futureCalendarSlots = calendarSlots.filter(isFutureSlot);
  const availableDates = [...new Set(futureCalendarSlots.filter(slot => slot.availability === 'OPEN').map(slot => slot.slot_date))].sort();

  useEffect(() => {
    let current = true;
    setReferenceLoading(true);
    setReferenceError('');
    Promise.all([api.listWorkshopCities(), api.listWorkshopSpecialties()])
      .then(([cityItems, specialtyItems]) => {
        if (current) { setCities(cityItems); setSpecialties(specialtyItems); }
      })
      .catch(failure => { if (current) setReferenceError(failure.message); })
      .finally(() => { if (current) setReferenceLoading(false); });
    return () => { current = false; };
  }, [referenceAttempt]);

  useEffect(() => {
    let current = true;
    setCarsLoading(true);
    setCarsError('');
    api.listVehicles()
      .then(data => { if (current) { setCars(data); if (!selectedVehicleId && data.length) setSelectedVehicleId(String(data[0].id)); } })
      .catch(failure => { if (current) { setCars([]); setCarsError(failure.message); } })
      .finally(() => { if (current) setCarsLoading(false); });
    return () => { current = false; };
  }, [carsAttempt]);

  useEffect(() => {
    if (carsLoading || carsError) return;
    let current = true;
    setAppointmentsLoading(true);
    setAppointmentsError('');
    Promise.all([api.listAppointments(), ...cars.map(car => api.vehicleAppointmentHistory(car.id))])
      .then(([items, ...histories]) => {
        if (!current) return;
        const historyById = new Map(histories.flat().map(item => [item.appointment_id, item]));
        const vehicleById = new Map(cars.map(car => [car.id, car]));
        setAppointments(items.map(item => ({ ...item, ...(historyById.get(item.id) || {}), vehicle: vehicleById.get(item.vehicle_id) }))
          .sort((a, b) => `${b.slot_date || ''}${b.start_time || ''}`.localeCompare(`${a.slot_date || ''}${a.start_time || ''}`)));
      })
      .catch(failure => { if (current) { setAppointments([]); setAppointmentsError(failure.message); } })
      .finally(() => { if (current) setAppointmentsLoading(false); });
    return () => { current = false; };
  }, [cars, carsLoading, carsError]);

  useEffect(() => {
    if (modal !== 'book') return;
    let current = true;
    setWorkshopsLoading(true);
    setWorkshopsError('');
    api.listWorkshops()
      .then(items => { if (current) { setWorkshops(items); if (!selectedWorkshopId && items.length) setSelectedWorkshopId(String(items[0].id)); } })
      .catch(failure => { if (current) { setWorkshops([]); setWorkshopsError(failure.message); } })
      .finally(() => { if (current) setWorkshopsLoading(false); });
    return () => { current = false; };
  }, [modal, workshopAttempt]);

  useEffect(() => {
    if (modal !== 'search') return;
    let current = true;
    setSearchLoading(true);
    setSearchError('');
    api.listWorkshops({ q: query, cityId: city, specialtyId: service })
      .then(items => { if (current) setSearchWorkshops(items); })
      .catch(failure => { if (current) { setSearchWorkshops([]); setSearchError(failure.message); } })
      .finally(() => { if (current) setSearchLoading(false); });
    return () => { current = false; };
  }, [modal, query, city, service, searchAttempt]);

  useEffect(() => {
    if (modal !== 'book' || !selectedWorkshopId) {
      setCalendarSlots([]); setAvailabilityRange({ from: '', to: '' }); setCalendarLoading(false); return;
    }
    let current = true;
    const from = today();
    const to = addDateDays(from, 365);
    setCalendarLoading(true);
    setCalendarError('');
    setCalendarSlots([]);
    setAvailabilityRange({ from, to });
    const ranges = [];
    for (let offset = 0; offset <= 365; offset += 31) {
      ranges.push(api.workshopAvailability(selectedWorkshopId, addDateDays(from, offset), addDateDays(from, Math.min(offset + 30, 365))));
    }
    Promise.all(ranges)
      .then(results => { if (current) setCalendarSlots([...new Map(results.flat().map(slot => [slot.slot_id, slot])).values()]); })
      .catch(failure => { if (current) setCalendarError(failure.message); })
      .finally(() => { if (current) setCalendarLoading(false); });
    return () => { current = false; };
  }, [modal, selectedWorkshopId, availabilityAttempt]);

  useEffect(() => {
    if (modal !== 'book' || !selectedWorkshopId || !selectedDate) { setAvailableSlots([]); setSelectedSlotId(''); return; }
    if (calendarLoading) { setAvailableSlots([]); setSelectedSlotId(''); return; }
    if (availabilityRange.from && selectedDate >= availabilityRange.from && selectedDate <= availabilityRange.to) {
      setAvailableSlots(calendarSlots.filter(slot => slot.slot_date === selectedDate));
      setSlotsError('');
      setSelectedSlotId('');
      return;
    }
    let current = true;
    setSlotsLoading(true);
    setSlotsError('');
    setAvailableSlots([]);
    setSelectedSlotId('');
    api.workshopAvailability(selectedWorkshopId, selectedDate)
      .then(items => { if (current) setAvailableSlots(items); })
      .catch(failure => { if (current) setSlotsError(failure.message); })
      .finally(() => { if (current) setSlotsLoading(false); });
    return () => { current = false; };
  }, [modal, selectedWorkshopId, selectedDate, calendarSlots, calendarLoading, availabilityRange]);

  function action(id, search = '') {
    if (id === 'home') { setModal(null); return; }
    if (id === 'search') setQuery(search);
    if (id === 'book') { setBookingError(''); setReschedulingId(null); setSelectedDate(''); setDateInput(''); setSelectedSlotId(''); }
    if (id === 'notifications') notifications.loadList();
    setModal(id);
  }

  function startReview(item) {
    setReviewTarget(item);
    setReviewNotice('');
    setModal('review');
  }

  async function submitReview(body) {
    await api.createReview(body);
    setReviewNotice('نظر شما با موفقیت ثبت شد؛ ممنون از بازخورد شما!');
    setReviewTarget(null);
    setModal('appointments');
  }

  function openReviews(workshopId) {
    setReviewsWorkshopId(workshopId);
    setModal('reviews');
  }

  async function reloadAppointments() {
    setAppointmentsLoading(true);
    setAppointmentsError('');
    try {
      const [items, ...histories] = await Promise.all([api.listAppointments(), ...cars.map(car => api.vehicleAppointmentHistory(car.id))]);
      const historyById = new Map(histories.flat().map(item => [item.appointment_id, item]));
      const vehicleById = new Map(cars.map(car => [car.id, car]));
      setAppointments(items.map(item => ({ ...item, ...(historyById.get(item.id) || {}), vehicle: vehicleById.get(item.vehicle_id) }))
        .sort((a, b) => `${b.slot_date || ''}${b.start_time || ''}`.localeCompare(`${a.slot_date || ''}${a.start_time || ''}`)));
    } catch (failure) { setAppointmentsError(failure.message); }
    finally { setAppointmentsLoading(false); }
  }

  async function cancelAppointment(id) {
    setCancelingAppointment(id);
    setAppointmentsError('');
    try { await api.cancelAppointment(id); await reloadAppointments(); notifications.loadCount(); }
    catch (failure) { setAppointmentsError(failure.message); }
    finally { setCancelingAppointment(null); }
  }

  function startReschedule(item) {
    setReschedulingId(item.id);
    setSelectedWorkshopId(String(item.shop_id));
    setSelectedVehicleId(String(item.vehicle_id));
    setSelectedDate('');
    setDateInput('');
    setSelectedSlotId('');
    setBookingError('');
    setModal('book');
  }

  function book(event) {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(event.currentTarget));
    if (!selectedSlotId) { setBookingError('یک زمانِ در دسترس انتخاب کنید.'); return; }
    setSavingBooking(true);
    setBookingError('');
    const operation = reschedulingId
      ? api.rescheduleAppointment(reschedulingId, Number(selectedSlotId))
      : api.createAppointment({ vehicle_id: Number(data.vehicle_id), slot_id: Number(selectedSlotId), customer_note: data.customer_note.trim() || null });
    operation.then(async () => {
      setReschedulingId(null);
      await reloadAppointments();
      notifications.loadCount();
      setModal('appointments');
    }).catch(failure => {
      setBookingError(failure.message);
      if (failure.status === 409) {
        setAvailabilityAttempt(value => value + 1);
        reloadAppointments();
      }
    }).finally(() => setSavingBooking(false));
  }

  function updateManualDate(value) {
    const digits = value.replace(/[۰-۹]/g, digit => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(digit))).replace(/[٠-٩]/g, digit => String('٠١٢٣٤٥٦٧٨٩'.indexOf(digit))).replace(/[^\d]/g, '').slice(0, 8);
    const formatted = digits.length > 4 ? `${digits.slice(0, 4)}/${digits.slice(4, 6)}${digits.length > 6 ? `/${digits.slice(6)}` : ''}` : digits;
    setDateInput(formatted);
    if (digits.length !== 8) { setSelectedDate(''); setSelectedSlotId(''); return; }
    const isoDate = parseJalaliDate(`${digits.slice(0, 4)}/${digits.slice(4, 6)}/${digits.slice(6)}`);
    setSelectedDate(isoDate);
    setSelectedSlotId('');
  }

  const titles = { search: 'جستجوی تعمیرگاه', book: 'رزرو نوبت', cars: 'خودروهای من', appointments: 'نوبت‌های من', history: 'سوابق خدمات', notifications: 'اعلان‌ها', profile: 'پروفایل', review: 'ثبت نظر و امتیاز', reviews: 'نظرات تعمیرگاه' };
  return <Dashboard role="customer" active={['search', 'appointments', 'profile'].includes(modal) ? modal : 'home'} onAction={action} unreadCount={notifications.unreadCount}>
    <div className="customer">
      <section className="customer-discovery">
      <h1 className="customer-intro">بهترین خدمات را برای خودروی خود پیدا کنید.</h1>
      <p className="desktop-intro">تعمیرگاه مورد نظر را پیدا کنید و برای مراقبت از خودروی خود برنامه بریزید.</p>
      <form onSubmit={event => { event.preventDefault(); action('search'); }}>
        <div className="search-filters"><div className="select-field"><SearchPicker id="customer-city" label="شهر" options={cityOptions} value={city} onChange={setCity} placeholder={referenceLoading ? 'در حال دریافت شهرها…' : 'جستجو یا انتخاب شهر'} disabled={referenceLoading || !!referenceError} /></div><div className="select-field"><SearchPicker id="customer-specialty" label="خدمات" options={specialtyOptions} value={service} onChange={setService} placeholder={referenceLoading ? 'در حال دریافت خدمات…' : 'جستجو یا انتخاب خدمت'} disabled={referenceLoading || !!referenceError} /></div></div>
        {referenceLoading && <p role="status">در حال دریافت شهرها و تخصص‌ها…</p>}
        {referenceError && <div className="vehicle-error"><p className="error" role="alert">{referenceError}</p><button type="button" className="secondary" onClick={() => setReferenceAttempt(value => value + 1)}>دریافت دوبارهٔ شهرها و تخصص‌ها</button></div>}
        <button className="primary search-submit" type="submit">جستجوی تعمیرگاه</button>
      </form>
      </section>
      <div className="customer-columns"><section>
      <SectionTitle>دسترسی سریع</SectionTitle>
      <div className="quick-grid"><QuickAction icon="calendar" onClick={() => { setBookingError(''); action('book'); }}>رزرو نوبت</QuickAction><QuickAction icon="car" onClick={() => action('cars')}>خودروهای من</QuickAction><QuickAction icon="calendar" onClick={() => action('appointments')}>نوبت‌های من</QuickAction><QuickAction icon="document" onClick={() => action('history')}>سوابق خدمات</QuickAction></div>
      </section><section>
      <SectionTitle>نوبت‌های پیش رو</SectionTitle>
      <article className="card appointment-preview"><div className="appointment-top"><h3>{next ? next.shop_name : appointmentsLoading ? 'در حال دریافت نوبت‌ها…' : 'هنوز نوبتی ثبت نکرده‌اید'}</h3><span className="tag">{next ? 'ثبت‌شده' : 'بدون نوبت'}</span></div><div className="appointment-bottom"><p>{next ? `${appointmentTime(next)} · ${next.vehicle?.brand_name || ''} ${next.vehicle?.model_name || ''}` : 'برای بررسی اولیه خودرو نوبت بگیرید.'}</p><button className="text-button" onClick={() => action(next ? 'appointments' : 'book')}>{next ? 'مشاهده نوبت' : 'رزرو نوبت'}</button></div></article>
      <SectionTitle>تعمیرگاه‌های پیشنهادی</SectionTitle>
      <article className="card recommendation"><div className="recommendation-art"><Icon name="wrench" /></div><div className="recommendation-copy"><h3>تعمیرگاه‌های نزدیک شما</h3><p>جستجو بر اساس شهر و نوع خدمت</p><button className="primary" onClick={() => action('search')}>مشاهده و رزرو</button></div></article>
      </section></div>
    </div>
    {modal && <Modal title={titles[modal]} onClose={() => setModal(null)} className={modal === 'cars' ? 'vehicles-modal' : ''}>
      {modal === 'search' && <>
        <form className="form-stack" onSubmit={event => event.preventDefault()}><label>نام تعمیرگاه<input value={query} onChange={event => setQuery(event.target.value)} placeholder="جستجو..." /></label></form>
        {searchLoading && <p role="status">در حال جستجوی تعمیرگاه‌ها…</p>}
        {searchError && <div className="vehicle-error"><p className="error" role="alert">{searchError}</p><button className="secondary" onClick={() => setSearchAttempt(value => value + 1)}>جستجوی دوباره</button></div>}
        {!searchLoading && !searchError && (searchWorkshops.length ? <div className="panel-list">{searchWorkshops.map(item => <article className="panel-item" key={item.id}>
          <h3>{item.name}</h3>
          <p>{cities.find(cityItem => cityItem.id === item.city_id)?.name || ''} · {item.address}</p>
          <p>{specialties.filter(specialtyItem => item.specialty_ids.includes(specialtyItem.id)).map(specialtyItem => specialtyItem.name).join('، ')}</p>
          <p className="vehicle-actions">
            <button className="primary" onClick={() => { setSelectedWorkshopId(String(item.id)); action('book'); }}>رزرو نوبت</button>
            <button className="secondary" onClick={() => openReviews(item.id)}>نظرات و امتیاز</button>
          </p>
        </article>)}</div> : <Empty icon="search">تعمیرگاهی با این مشخصات پیدا نشد.</Empty>)}
      </>}
      {modal === 'book' && <form className="form-stack" onSubmit={book}>
        <label>تعمیرگاه<SelectField label="تعمیرگاه" value={selectedWorkshopId} onChange={event => { setSelectedWorkshopId(event.target.value); setSelectedDate(''); setDateInput(''); setSelectedSlotId(''); setAvailableSlots([]); }} required><option value="">انتخاب تعمیرگاه</option>{workshops.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</SelectField></label>
        {workshopsLoading && <p role="status">در حال دریافت تعمیرگاه‌ها…</p>}
        {workshopsError && <div className="vehicle-error"><p className="error" role="alert">{workshopsError}</p><button type="button" className="secondary" onClick={() => setWorkshopAttempt(value => value + 1)}>دریافت دوبارهٔ تعمیرگاه‌ها</button></div>}
        {!workshopsLoading && !workshopsError && !workshops.length && <p className="muted" role="status">تعمیرگاه فعالی برای رزرو پیدا نشد.</p>}
        <label>خودرو<SelectField name="vehicle_id" label="خودرو" value={selectedVehicleId} onChange={event => setSelectedVehicleId(event.target.value)} required disabled={!!reschedulingId}>
          <option value="">انتخاب خودرو</option>{cars.map(car => <option key={car.id} value={car.id}>{car.brand_name} {car.model_name} — {plateLabel(car.plate_number)}</option>)}
        </SelectField></label>
        {carsLoading && <p role="status">در حال دریافت خودروها…</p>}
        {carsError && <div className="vehicle-error"><p className="error" role="alert">{carsError}</p><button type="button" className="secondary" onClick={() => setCarsAttempt(value => value + 1)}>دریافت دوبارهٔ خودروها</button></div>}
        {!carsLoading && !carsError && !cars.length && <p className="muted" role="status">برای رزرو نوبت ابتدا خودرو ثبت کنید.</p>}
      <div className="booking-date-picker">
          <span className="booking-field-label">تاریخ‌های آزاد تعمیرگاه</span>
          {!selectedWorkshopId && <p className="muted" role="status">ابتدا تعمیرگاه را انتخاب کنید.</p>}
          {calendarLoading && <p role="status">در حال دریافت تاریخ‌های آزاد…</p>}
          {calendarError && <div className="vehicle-error"><p className="error" role="alert">{calendarError}</p><button type="button" className="secondary" onClick={() => setAvailabilityAttempt(value => value + 1)}>دریافت دوبارهٔ زمان‌های آزاد</button></div>}
          {!calendarLoading && !calendarError && selectedWorkshopId && !futureCalendarSlots.length && <p className="muted" role="status">برای این تعمیرگاه نوبت آزادی در بازهٔ آینده ثبت نشده است.</p>}
          {!calendarLoading && !calendarError && futureCalendarSlots.length > 0 && !availableDates.length && <p className="muted" role="status">همهٔ نوبت‌های تاریخ‌دار این تعمیرگاه رزرو شده‌اند.</p>}
          {!calendarLoading && !calendarError && availableDates.length > 0 && <div className="booking-date-grid" role="group" aria-label="تاریخ‌های دارای زمان آزاد">
            {availableDates.map(date => <button type="button" key={date} className={`booking-date${selectedDate === date ? ' is-selected' : ''}`} aria-pressed={selectedDate === date} onClick={() => { setSelectedDate(date); setDateInput(formatJalaliInput(date)); setSelectedSlotId(''); }}>{formatJalaliDate(date)}</button>)}
          </div>}
        </div>
        <label>یا تاریخ دلخواه را وارد کنید<input type="text" name="date" inputMode="numeric" autoComplete="off" placeholder="۱۴۰۵/۰۹/۱۶" value={dateInput} onChange={event => updateManualDate(event.target.value)} required /></label>
        <div className="booking-times">
          {selectedDate && <p className="muted">زمان‌های {formatJalaliDate(selectedDate)}</p>}
          {selectedDate && selectedDate < today() && <p className="error" role="alert">تاریخ باید امروز یا بعد از آن باشد.</p>}
          {calendarLoading && <p role="status">در حال دریافت زمان‌ها…</p>}
          {calendarError && !slotsError && <p className="error" role="alert">{calendarError}</p>}
          {slotsLoading && <p role="status">در حال دریافت زمان‌ها…</p>}
          {slotsError && <p className="error" role="alert">{slotsError}</p>}
          {!calendarLoading && !slotsLoading && !slotsError && selectedDate && selectedDate >= today() && !displaySlots.length && <p className="muted" role="status">برای این تاریخ زمانی ثبت نشده است.</p>}
          {!slotsLoading && !slotsError && displaySlots.length > 0 && <div className="booking-slot-grid" role="group" aria-label="زمان‌های تعمیرگاه">
            {displaySlots.map(slot => {
              const isOpen = slot.availability === 'OPEN';
              const selected = String(slot.slot_id) === selectedSlotId;
              return <button type="button" key={slot.slot_id} className={`booking-slot ${isOpen ? 'is-open' : 'is-full'}`} aria-pressed={selected} disabled={!isOpen} onClick={() => setSelectedSlotId(String(slot.slot_id))}>
                <span>{slot.start_time.slice(0, 5)} تا {slot.end_time.slice(0, 5)}</span><small>{isOpen ? 'آزاد' : 'رزرو شده'}</small>
              </button>;
            })}
          </div>}
          {selectedDate && !slotsLoading && !slotsError && !futureSlots.length && displaySlots.length > 0 && <p className="muted" role="status">همهٔ زمان‌های این تاریخ رزرو شده‌اند.</p>}
          <input type="hidden" name="slot_id" value={selectedSlotId} required />
        </div>
        {!reschedulingId && <label>یادداشت برای تعمیرگاه<input name="customer_note" maxLength={2000} placeholder="اختیاری" /></label>}
        {bookingError && <p className="error" role="alert">{bookingError}</p>}
        <button className="primary" disabled={savingBooking || carsLoading || !!carsError || !cars.length || workshopsLoading || !!workshopsError || !workshops.length || slotsLoading || !selectedSlotId}>{savingBooking ? 'در حال ثبت…' : reschedulingId ? 'ثبت زمان جدید' : 'ثبت نوبت'}</button>
      </form>}
      {modal === 'cars' && <Vehicles cars={cars} loading={carsLoading} error={carsError} onRetry={() => setCarsAttempt(value => value + 1)} onChange={setCars} />}
      {modal === 'appointments' && <>
        {reviewNotice && <p className="success" role="status">{reviewNotice}</p>}
        <Appointments appointments={appointments} loading={appointmentsLoading} error={appointmentsError} cancelingId={cancelingAppointment} onCancel={cancelAppointment} onReschedule={startReschedule} onReview={startReview} onRetry={reloadAppointments} />
      </>}
      {modal === 'history' && <Empty>هنوز خدمتی برای خودروهای شما ثبت نشده است.</Empty>}
      {modal === 'notifications' && <Notifications source={notifications} />}
      {modal === 'review' && reviewTarget && <ReviewForm appointmentId={reviewTarget.id} shopName={reviewTarget.shop_name} onSubmit={submitReview} />}
      {modal === 'reviews' && <WorkshopReviews workshopId={reviewsWorkshopId} onCloseModal={() => setModal('search')} />}
      {modal === 'profile' && <AccountPanel />}
    </Modal>}
  </Dashboard>;
}
