import { useEffect, useState } from 'react';
import { api } from './api.js';
import { Empty } from './components.jsx';
import WorkshopReviews from './reviews.jsx';
import SearchPicker from './SearchPicker.jsx';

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

export default function WorkshopBrowser({ filters, initialQuery = '', onBook }) {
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
        const items = await api.listWorkshops({ q: query, cityId: city, specialtyId: service, limit: 21, offset });
        if (current) setRows(items);
      } catch (failure) { if (current) setError(failure.message); }
      finally { if (current) setLoading(false); }
    }, 200);
    return () => { current = false; clearTimeout(timer); };
  }, [query, city, service, attempt, offset]);

  return <div className="workshop-browser">
    <form className="form-stack" onSubmit={event => event.preventDefault()}>
      <label>جستجوی تعمیرگاه<input type="search" value={query} onChange={event => { setOffset(0); setQuery(event.target.value); }} placeholder="نام تعمیرگاه، شهر یا خدمت" /></label>
    </form>
    {loading ? <p role="status">در حال جستجو…</p>
      : error ? <><p className="error" role="alert">{error}</p><button className="secondary" onClick={() => setAttempt(n => n + 1)}>تلاش دوباره</button></>
      : !rows.length ? <Empty icon="search">تعمیرگاهی با این مشخصات پیدا نشد.</Empty>
      : <>
        <div className="panel-list">{rows.slice(0, 20).map(shop => {
          const open = expanded === shop.id;
          const cityName = cities.find(item => item.id === shop.city_id)?.name;
          return <article className="panel-item workshop-result" key={shop.id}>
            <h3>{shop.name}</h3>
            <p>{[cityName, shop.address].filter(Boolean).join(' · ')}</p>
            <p>{specialties.filter(item => shop.specialty_ids.includes(item.id)).map(item => item.name).join('، ')}</p>
            <div className="vehicle-actions">
              <button className="primary" onClick={() => onBook(shop)}>رزرو نوبت</button>
              <button className="secondary" aria-expanded={open} onClick={() => setExpanded(open ? null : shop.id)}>{open ? 'بستن جزئیات' : 'ساعت کاری و نظرات'}</button>
            </div>
            {open && <div className="workshop-public-info">
              {shop.description && <p>{shop.description}</p>}
              <a href={`tel:${shop.phone}`}>تماس با تعمیرگاه · <bdi>{shop.phone}</bdi></a>
              <h4>ساعت کاری</h4><WorkingHours id={shop.id} />
              <h4>نظرات و امتیاز</h4><WorkshopReviews workshopId={shop.id} />
            </div>}
          </article>;
        })}</div>
      </>}
    {(offset > 0 || rows.length > 20) && <div className="vehicle-actions">
      <button className="secondary" disabled={!offset || loading} onClick={() => setOffset(offset - 20)}>قبلی</button>
      <button className="secondary" disabled={rows.length <= 20 || loading} onClick={() => setOffset(offset + 20)}>بعدی</button>
    </div>}
  </div>;
}
