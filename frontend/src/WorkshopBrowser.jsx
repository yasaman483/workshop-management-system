import { useEffect, useState } from 'react';
import { api } from './api.js';
import { Empty } from './components.jsx';
import WorkshopReviews from './reviews.jsx';
import { formatJalaliDate } from './dates.js';
import SearchPicker from './SearchPicker.jsx';
import WorkshopMap from './WorkshopMap.tsx';

const weekdays = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه'];

export function WorkshopFilters({ city, service, setCity, setService, cities, specialties, disabled }) {
  const options = items => items.map(item => ({ value: String(item.id), label: item.name }));
  return <div className="search-filters">
    <div className="select-field"><SearchPicker id="workshop-city" label="شهر" options={options(cities)} value={city} onChange={setCity} placeholder="جستجو یا انتخاب شهر" disabled={disabled} /></div>
    <div className="select-field"><SearchPicker id="workshop-specialty" label="خدمات" options={options(specialties)} value={service} onChange={setService} placeholder="جستجو یا انتخاب خدمت" disabled={disabled} /></div>
  </div>;
}

export function useWorkshopFilters() {
  const [city, setCity] = useState('');
  const [service, setService] = useState('');
  const [references, setReferences] = useState({ cities: [], specialties: [], disabled: true });
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let current = true;
    Promise.all([api.listWorkshopCities(), api.listWorkshopSpecialties()])
      .then(([cities, specialties]) => { if (current) setReferences({ cities, specialties, disabled: false }); })
      .catch(() => { if (current) setReferences({ cities: [], specialties: [], disabled: true, error: true }); });
    return () => { current = false; };
  }, [attempt]);
  return { ...references, city, service, setCity, setService, retry: () => setAttempt(n => n + 1) };
}

function WorkingHours({ id }) {
  const [hours, setHours] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let current = true;
    api.workingHours(id).then(rows => { if (current) setHours(rows); })
      .catch(failure => { if (current) setError(failure.message); });
    return () => { current = false; };
  }, [id]);
  if (error) return <p className="error" role="alert">{error}</p>;
  if (!hours) return <p role="status">در حال دریافت ساعت کاری…</p>;
  if (!hours.length) return <p>ساعت کاری ثبت نشده است.</p>;
  return <dl className="working-hours">{weekdays.map((name, index) => {
    const day = hours.find(item => item.weekday === index);
    return <div key={name}><dt>{name}</dt><dd>{day ? <>{day.open_time.slice(0, 5)} تا {day.close_time.slice(0, 5)}</> : 'تعطیل'}</dd></div>;
  })}</dl>;
}

function locationOrNull() {
  return new Promise(resolve => {
    if (!navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition(position => resolve(position.coords), () => resolve(null),
      { timeout: 6000, maximumAge: 300000 });
  }).catch(() => null);
}

async function suggested(city, service) {
  const coords = await locationOrNull();
  const params = new URLSearchParams({ limit: '50', max_slots: '50' });
  if (city) params.set('city_id', city);
  if (service) params.set('specialty_id', service);
  if (coords) {
    params.set('latitude', coords.latitude);
    params.set('longitude', coords.longitude);
  }
  const { results, sorted_by } = await api.suggestions(params);
  const rows = results.map(row => ({
    ...row.workshop,
    distance: row.distance_km,
    first: row.available_slots[0],
    capacity: row.available_slots.reduce((sum, slot) => sum + slot.remaining_capacity, 0),
  }));
  // The API already orders by exact distance before rounding the displayed kilometers.
  if (sorted_by !== 'distance') rows.sort((a, b) => b.capacity - a.capacity);
  return rows;
}

function GuestWorkshopMap({ shop }) {
  const [visible, setVisible] = useState(false);
  const { latitude, longitude } = shop;
  if (!Number.isFinite(latitude) || Math.abs(latitude) > 90 ||
      !Number.isFinite(longitude) || Math.abs(longitude) > 180) {
    return <p>موقعیت این تعمیرگاه روی نقشه ثبت نشده است.</p>;
  }
  return <div className="guest-workshop-map">
    <button type="button" className="secondary" aria-expanded={visible} onClick={() => setVisible(!visible)}>
      {visible ? 'بستن نقشه' : 'مشاهدهٔ تعمیرگاه روی نقشه'}
    </button>
    {visible && <section aria-label={`موقعیت ${shop.name} روی نقشه`}>
      <WorkshopMap position={[latitude, longitude]} readOnly onPick={() => {}} />
    </section>}
  </div>;
}

export default function WorkshopBrowser({ filters, initialQuery = '', suggestions = false, showGuestMap = false, onBook }) {
  const { city, service, cities, specialties } = filters;
  const [query, setQuery] = useState(initialQuery);
  const [rows, setRows] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [offset, setOffset] = useState(0);
  const [expanded, setExpanded] = useState(null);

  useEffect(() => {
    let current = true;
    setLoading(true);
    setError('');
    setExpanded(null);
    const timer = setTimeout(async () => {
      try {
        const items = suggestions ? await suggested(city, service)
          : await api.listWorkshops({ q: query, cityId: city, specialtyId: service, limit: 21, offset });
        if (current) setRows(items);
      } catch (failure) { if (current) setError(failure.message); }
      finally { if (current) setLoading(false); }
    }, suggestions ? 0 : 200);
    return () => { current = false; clearTimeout(timer); };
  }, [query, city, service, attempt, offset, suggestions]);

  return <div className="workshop-browser">
    {!suggestions && <form className="form-stack" onSubmit={event => event.preventDefault()}>
      <label>جستجوی تعمیرگاه<input type="search" value={query} onChange={event => { setOffset(0); setQuery(event.target.value); }} placeholder="نام تعمیرگاه، شهر یا خدمت" /></label>
    </form>}
    {loading ? <p role="status">{suggestions ? 'در حال بررسی موقعیت و ظرفیت تعمیرگاه‌ها…' : 'در حال جستجو…'}</p>
      : error ? <><p className="error" role="alert">{error}</p><button className="secondary" onClick={() => setAttempt(n => n + 1)}>تلاش دوباره</button></>
      : !rows.length ? <Empty icon="search">{suggestions ? 'در هفت روز آینده نوبت آزادی با این شرایط پیدا نشد.' : 'تعمیرگاهی با این مشخصات پیدا نشد.'}</Empty>
      : <>
        {suggestions && <p className="muted">{rows[0].distance != null ? 'نزدیک‌ترین تعمیرگاه‌ها' : 'بیشترین ظرفیت آزاد'} در هفت روز آینده</p>}
        <div className="panel-list">{rows.slice(0, suggestions ? rows.length : 20).map(shop => {
          const open = expanded === shop.id;
          const toggleDetails = () => setExpanded(open ? null : shop.id);
          const cityName = cities.find(item => item.id === shop.city_id)?.name;
          return <article className="panel-item workshop-result" key={shop.id}>
            <h3>{showGuestMap
              ? <button type="button" className="workshop-name" aria-expanded={open} onClick={toggleDetails}>{shop.name}</button>
              : shop.name}</h3>
            <p>{[cityName, shop.address].filter(Boolean).join(' · ')}</p>
            <p>{specialties.filter(item => shop.specialty_ids.includes(item.id)).map(item => item.name).join('، ')}</p>
            {suggestions && <p className="suggestion-info">
              {shop.distance != null && <span>{shop.distance.toLocaleString('fa-IR')} کیلومتر</span>}
              <span>{shop.capacity.toLocaleString('fa-IR')} ظرفیت آزاد</span>
              {shop.first && <span>{formatJalaliDate(shop.first.slot_date)}، ساعت {shop.first.start_time.slice(0, 5)}</span>}
            </p>}
            <div className="vehicle-actions">
              <button className="primary" onClick={() => onBook(shop)}>رزرو نوبت</button>
              <button className="secondary" aria-expanded={open} onClick={toggleDetails}>{open ? 'بستن جزئیات' : 'ساعت کاری و نظرات'}</button>
            </div>
            {open && <div className="workshop-public-info">
              {showGuestMap && <GuestWorkshopMap shop={shop} />}
              {shop.description && <p>{shop.description}</p>}
              <a href={`tel:${shop.phone}`}>تماس با تعمیرگاه · <bdi>{shop.phone}</bdi></a>
              <h4>ساعت کاری</h4><WorkingHours id={shop.id} />
              <h4>نظرات و امتیاز</h4><WorkshopReviews workshopId={shop.id} />
            </div>}
          </article>;
        })}</div>
      </>}
    {!suggestions && (offset > 0 || rows.length > 20) && <div className="vehicle-actions">
      <button className="secondary" disabled={!offset || loading} onClick={() => setOffset(offset - 20)}>قبلی</button>
      <button className="secondary" disabled={rows.length <= 20 || loading} onClick={() => setOffset(offset + 20)}>بعدی</button>
    </div>}
  </div>;
}
