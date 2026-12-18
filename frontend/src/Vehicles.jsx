import { useEffect, useState } from 'react';
import { api, normalizeDigits } from './api.js';
import { formatJalaliDate } from './dates.js';
import { Empty, Icon } from './components.jsx';
import { emptyVehicle, plateLetters, vehicleChanges, vehiclePayload, vehicleTypes, vehicleValidation } from './vehicles.js';
import SearchPicker from './SearchPicker.jsx';
import './vehicles.css';

function VehicleForm({ vehicle, brands, onSaved, onCancel }) {
  const [values, setValues] = useState(() => vehicle ? vehiclePayload(vehicle) : { ...emptyVehicle });
  const [brandId, setBrandId] = useState(() => vehicle ? String(brands.find(brand => brand.name === vehicle.brand_name)?.id || '') : '');
  const [models, setModels] = useState([]);
  const [loading, setLoading] = useState(false);
  const [modelError, setModelError] = useState('');
  const [attempt, setAttempt] = useState(0);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  const selectedModel = models.find(model => model.id === Number(values.model_id));

  useEffect(() => {
    if (!brandId) return;
    let current = true;
    setLoading(true);
    setModelError('');
    api.vehicleModels(brandId)
      .then(data => { if (current) setModels(data); })
      .catch(failure => { if (current) setModelError(failure.message); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [brandId, attempt]);

  function field(name, value) {
    setValues(previous => ({ ...previous, [name]: value }));
    setError('');
  }

  async function save(event) {
    event.preventDefault();
    if (saving) return;
    const data = vehiclePayload(values);
    const validation = vehicleValidation(data);
    if (validation || !selectedModel) { setError(validation || 'مدل خودرو را از فهرست برند انتخاب کنید.'); return; }
    const body = vehicle ? vehicleChanges(data, vehicle) : data;
    if (!Object.keys(body).length) { setError('تغییری در اطلاعات خودرو ایجاد نشده است.'); return; }
    setSaving(true);
    setError('');
    try {
      const saved = vehicle ? await api.updateVehicle(vehicle.id, body) : await api.createVehicle(body);
      onSaved(saved);
    } catch (failure) { setError(failure.message); }
    finally { setSaving(false); }
  }

  return <form className="form-stack vehicle-form" onSubmit={save} noValidate>
    <h3>{vehicle ? 'ویرایش خودرو' : 'افزودن خودرو'}</h3>
    <fieldset className="vehicle-fields" disabled={saving}>
      <div className="vehicle-selects">
        <div className="brand-picker">
          <label htmlFor="vehicle-brand">برند خودرو</label>
          <SearchPicker keepSelection id="vehicle-brand" label="برند خودرو" placeholder="انتخاب برند" value={brandId}
            options={brands.map(brand => ({ value: String(brand.id), label: brand.name }))}
            onChange={id => {
              if (id === brandId) return;
              setBrandId(id); setModels([]); setModelError(''); setLoading(Boolean(id)); field('model_id', '');
            }} />
        </div>
        <label>مدل خودرو<select aria-label="مدل خودرو" value={values.model_id} onChange={event => field('model_id', event.target.value)} disabled={!brandId || loading || !!modelError} required>
          <option value="">{loading ? 'در حال دریافت…' : 'انتخاب مدل'}</option>{models.map(model => <option key={model.id} value={model.id}>{model.name}</option>)}
        </select></label>
      </div>
      {modelError && <div className="vehicle-error"><p className="error" role="alert">{modelError}</p><button type="button" className="text-button" onClick={() => setAttempt(value => value + 1)}>دریافت دوباره مدل‌ها</button></div>}
      {brandId && !loading && !modelError && !models.length && <p className="muted" role="status">برای این برند مدلی ثبت نشده است.</p>}
      {selectedModel && <p className="vehicle-kind">نوع خودرو: <strong>{vehicleTypes[selectedModel.vehicle_type] || selectedModel.vehicle_type}</strong></p>}
      <fieldset className="vehicle-plate-field">
        <legend>پلاک خودرو</legend>
        <div className="vehicle-plate-inputs" dir="ltr">
          <label>دو رقم<input aria-label="دو رقم اول پلاک" value={values.plate_left} onChange={event => field('plate_left', normalizeDigits(event.target.value))} inputMode="numeric" maxLength={2} placeholder="۱۲" autoComplete="off" /></label>
          <label>حرف<select aria-label="حرف پلاک" value={values.plate_letter} onChange={event => field('plate_letter', event.target.value)} dir="rtl"><option value="">حرف</option>{plateLetters.map(letter => <option key={letter}>{letter}</option>)}</select></label>
          <label>سه رقم<input aria-label="سه رقم پلاک" value={values.plate_serial} onChange={event => field('plate_serial', normalizeDigits(event.target.value))} inputMode="numeric" maxLength={3} placeholder="۳۴۵" autoComplete="off" /></label>
          <label className="plate-region">ایران<input aria-label="کد ایران" value={values.plate_region} onChange={event => field('plate_region', normalizeDigits(event.target.value))} inputMode="numeric" maxLength={2} placeholder="۶۷" autoComplete="off" /></label>
        </div>
      </fieldset>
      <p className="vehicle-help">پلاک را از چپ به راست وارد کنید. اعداد فارسی و انگلیسی پذیرفته می‌شوند.</p>
    </fieldset>
    {error && <p className="error" role="alert">{error}</p>}
    <div className="vehicle-actions"><button className="primary" disabled={saving || loading || !!modelError || !brands.length}>{saving ? 'در حال ذخیره…' : vehicle ? 'ذخیره تغییرات' : 'ثبت خودرو'}</button><button className="secondary" type="button" onClick={onCancel} disabled={saving}>انصراف</button></div>
  </form>;
}

export default function Vehicles({ cars, loading, error, onRetry, onChange }) {
  const [brands, setBrands] = useState([]);
  const [catalogLoading, setCatalogLoading] = useState(true);
  const [catalogError, setCatalogError] = useState('');
  const [catalogAttempt, setCatalogAttempt] = useState(0);
  const [editing, setEditing] = useState(null);
  const [deleting, setDeleting] = useState(null);
  const [busy, setBusy] = useState(false);
  const [mutationError, setMutationError] = useState('');
  const [notice, setNotice] = useState('');
  const [historyOpen, setHistoryOpen] = useState(null);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [historyError, setHistoryError] = useState('');
  const [appointmentHistory, setAppointmentHistory] = useState([]);

  useEffect(() => {
    let current = true;
    setCatalogLoading(true);
    setCatalogError('');
    api.vehicleBrands()
      .then(data => { if (current) setBrands(data); })
      .catch(failure => { if (current) setCatalogError(failure.message); })
      .finally(() => { if (current) setCatalogLoading(false); });
    return () => { current = false; };
  }, [catalogAttempt]);

  function startEdit(vehicle) {
    setEditing(vehicle); setDeleting(null); setMutationError(''); setNotice('');
  }

  async function toggleAppointmentHistory(vehicleId, force = false) {
    if (historyOpen === vehicleId && !force) {
      setHistoryOpen(null);
      return;
    }
    setHistoryOpen(vehicleId);
    setHistoryLoading(true);
    setHistoryError('');
    try { setAppointmentHistory(await api.vehicleAppointmentHistory(vehicleId)); }
    catch (failure) { setAppointmentHistory([]); setHistoryError(failure.message); }
    finally { setHistoryLoading(false); }
  }

  async function remove(id) {
    if (busy) return;
    setBusy(true); setMutationError(''); setNotice('');
    try {
      await api.deleteVehicle(id);
      onChange(cars.filter(car => car.id !== id));
      setDeleting(null); setNotice('خودرو حذف شد.');
    } catch (failure) { setMutationError(failure.message); }
    finally { setBusy(false); }
  }

  return <div className="vehicles-panel">
    <div className="vehicles-toolbar"><p>خودروهای خود را ثبت و مدیریت کنید.</p><button className="primary" disabled={loading || !!error || catalogLoading || !!catalogError || !brands.length || busy || editing !== null} onClick={() => startEdit('new')}><Icon name="plus" />افزودن خودرو</button></div>
    {notice && <p className="success" role="status">{notice}</p>}
    {loading && <p role="status">در حال دریافت خودروها…</p>}
    {error && <div className="vehicle-error"><p className="error" role="alert">{error}</p><button className="secondary" onClick={onRetry}>دریافت دوباره خودروها</button></div>}
    {catalogLoading && <p className="muted" role="status">در حال دریافت برندها…</p>}
    {catalogError && <div className="vehicle-error"><p className="error" role="alert">{catalogError}</p><button className="secondary" onClick={() => setCatalogAttempt(value => value + 1)}>دریافت دوباره برندها</button></div>}
    {!catalogLoading && !catalogError && !brands.length && <p className="muted" role="status">فهرست برندها هنوز در دسترس نیست.</p>}
    {mutationError && <p className="error" role="alert">{mutationError}</p>}
    <div className={`vehicle-layout ${editing !== null ? 'with-form' : ''}`}>
      {editing !== null && <VehicleForm key={editing === 'new' ? 'new' : editing.id} vehicle={editing === 'new' ? null : editing} brands={brands} onCancel={() => setEditing(null)} onSaved={saved => {
        onChange(editing === 'new' ? [...cars, saved] : cars.map(car => car.id === saved.id ? saved : car));
        setNotice(editing === 'new' ? 'خودرو ثبت شد.' : 'اطلاعات خودرو به‌روز شد.'); setEditing(null);
      }} />}
      {!loading && !error && <div className="vehicle-list">{cars.length ? cars.map(car => <article className="vehicle-card" key={car.id}>
        <div className="vehicle-card-heading"><span className="icon-circle"><Icon name="car" /></span><div><h3>{car.brand_name} {car.model_name}</h3><p>{vehicleTypes[car.vehicle_type] || car.vehicle_type}</p></div></div>
        <div className="vehicle-plate" aria-label={`پلاک ${car.plate_number}`} dir="ltr"><span>{car.plate_left}</span><span>{car.plate_letter}</span><span>{car.plate_serial}</span><span className="vehicle-plate-region"><small>ایران</small>{car.plate_region}</span></div>
        <p><button type="button" className="text-button" onClick={() => toggleAppointmentHistory(car.id)}>{historyOpen === car.id ? 'بستن نوبت‌های خودرو' : 'مشاهدهٔ نوبت‌های خودرو'}</button></p>
        {historyOpen === car.id && <div className="panel-list" aria-live="polite">
          {historyLoading && <p role="status">در حال دریافت نوبت‌ها…</p>}
          {historyError && <div className="vehicle-error"><p className="error" role="alert">{historyError}</p><button type="button" className="secondary" onClick={() => toggleAppointmentHistory(car.id, true)}>دریافت دوباره</button></div>}
          {!historyLoading && !historyError && (appointmentHistory.length ? appointmentHistory.map(item => <article className="panel-item" key={item.appointment_id}>
            <h3>{item.shop_name}</h3>
            <p><time dateTime={`${item.slot_date}T${item.start_time}`}>{formatJalaliDate(item.slot_date)}، {item.start_time.slice(0, 5)} تا {item.end_time.slice(0, 5)}</time></p>
            <span className="tag">{{ BOOKED: 'رزروشده', ATTENDED: 'انجام‌شده', CANCELLED: 'لغوشده', NO_SHOW: 'عدم مراجعه' }[item.status] || item.status}</span>
            {item.shop_note && <p>{item.shop_note}</p>}
          </article>) : <Empty icon="calendar">برای این خودرو نوبتی ثبت نشده است.</Empty>)}
        </div>}
        {deleting === car.id ? <div className="vehicle-delete-confirm"><p>این خودرو حذف شود؟</p><div className="vehicle-actions"><button className="danger-button" onClick={() => remove(car.id)} disabled={busy}>{busy ? 'در حال حذف…' : 'تأیید حذف'}</button><button className="text-button" onClick={() => setDeleting(null)} disabled={busy}>انصراف از حذف</button></div></div> : <div className="vehicle-actions"><button className="secondary" disabled={catalogLoading || !!catalogError || !brands.length || busy || editing !== null} onClick={() => startEdit(car)}><Icon name="edit" />ویرایش خودرو</button><button className="danger-button" disabled={busy || editing !== null} onClick={() => { setDeleting(car.id); setMutationError(''); setNotice(''); }}>حذف خودرو</button></div>}
      </article>) : <Empty icon="car">هنوز خودرویی ثبت نکرده‌اید.</Empty>}</div>}
    </div>
  </div>;
}
