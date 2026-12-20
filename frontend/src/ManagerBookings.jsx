import { useEffect, useState } from 'react';
import { api } from './api.js';
import { api as managerApi } from './api.ts';
import { Modal } from './components.jsx';
import { formatJalaliDate, isFutureSlot } from './dates.js';
import { plateLabel } from './vehicles.js';
import { RatingSummary, ReviewForm, ReviewList } from './reviews.jsx';

const statuses = { BOOKED: 'ثبت‌شده', ATTENDED: 'مراجعه کرده', CANCELLED: 'لغوشده', NO_SHOW: 'مراجعه نکرده' };

function OwnerHistory({ id }) {
  const [history, setHistory] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => {
    let current = true;
    api.customerReviews(id).then(data => { if (current) setHistory(data); })
      .catch(failure => { if (current) setError(failure.message); });
    return () => { current = false; };
  }, [id]);
  if (error) return <p className="error" role="alert">{error}</p>;
  if (!history) return <p role="status">در حال دریافت نظرات…</p>;
  return <>
    <h3>{history.first_name} {history.last_name}</h3>
    {history.review_count > 0 && <RatingSummary rating={history} />}
    <ReviewList reviews={history.reviews} />
  </>;
}

function ChangeStatus({ shopId, item, onSaved }) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [status, setStatus] = useState('BOOKED');
  const started = !isFutureSlot(item);
  async function submit(event) {
    event.preventDefault();
    const note = new FormData(event.currentTarget).get('note').trim();
    setPending(true);
    try {
      await api.changeAppointment(shopId, item.id, { status, note: note || null });
      onSaved('وضعیت نوبت به «' + statuses[status] + '» تغییر کرد.');
    } catch (failure) { setError(failure.message); setPending(false); }
  }
  return <form className="form-stack" onSubmit={submit}>
    <strong>{item.customer.first_name} {item.customer.last_name} · {formatJalaliDate(item.slot_date)}، {item.start_time.slice(0, 5)}</strong>
    <label>وضعیت نوبت<select value={status} onChange={event => { setError(''); setStatus(event.target.value); }} disabled={pending}>
      {Object.entries(statuses).map(([key, label]) => <option key={key} value={key}
        disabled={!started && (key === 'ATTENDED' || key === 'NO_SHOW')}>{label}</option>)}
    </select></label>
    <label>یادداشت تعمیرگاه (اختیاری)<textarea name="note" defaultValue={item.shop_note || ''} maxLength={1000} /></label>
    <small>بعد از ذخیره، وضعیت نهایی می‌شود. ثبت مراجعه یا عدم مراجعه از زمان شروع نوبت امکان‌پذیر است.</small>
    {error && <p className="error" role="alert">{error}</p>}
    <button className={status === 'CANCELLED' ? 'danger-button' : 'primary'} disabled={pending || status === 'BOOKED'}>
      {pending ? 'در حال ذخیره…' : status === 'CANCELLED' ? 'تأیید لغو نوبت' : 'تأیید تغییر وضعیت'}
    </button>
  </form>;
}

export default function ManagerBookings({ shopId }) {
  const [status, setStatus] = useState('BOOKED');
  const [offset, setOffset] = useState(0);
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [dialog, setDialog] = useState(null);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let current = true;
    setLoading(true);
    setError('');
    managerApi.workshopAppointments(shopId, status, offset)
      .then(rows => {
        if (!current) return;
        if (!rows.length && offset) setOffset(offset - 20);
        setItems(rows);
      })
      .catch(failure => { if (current) setError(failure.message); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [shopId, status, offset, attempt]);

  const selected = dialog?.item;
  return <>
    <div className="section-head">
      <h2>مدیریت نوبت‌ها</h2>
      <button className="secondary" disabled={loading} onClick={() => setAttempt(n => n + 1)}>به‌روزرسانی</button>
    </div>
    <div className="booking-filters" aria-label="فیلتر وضعیت نوبت">
      {Object.entries(statuses).map(([key, label]) => <button key={key} aria-pressed={status === key}
        className={status === key ? 'primary' : 'quiet'} onClick={() => { setStatus(key); setOffset(0); setNotice(''); }}>{label}</button>)}
    </div>
    {notice && <p role="status" className="success">{notice}</p>}
    {loading ? <p className="api-note" role="status">در حال دریافت نوبت‌ها…</p> :
      error ? <p role="alert" className="error">{error}</p> :
      !items.length ? <p className="api-note">نوبتی با این وضعیت پیدا نشد.</p> :
      <div className="appointment-list">{items.slice(0, 20).map(item => {
        const name = item.customer.first_name + ' ' + item.customer.last_name;
        return <article className="card manager-appointment-card" key={item.id}>
          <div className="appointment-card-head">
            <div>
              <h3>{item.status === 'BOOKED'
                ? <button className="text-button owner-history" onClick={() => setDialog({ item, type: 'history' })}>{name} · نظرات مالک خودرو</button>
                : name}</h3>
              <a dir="ltr" href={'tel:' + item.customer.phone}>{item.customer.phone}</a>
            </div>
            <span className={'status' + (['CANCELLED','NO_SHOW'].includes(item.status) ? ' inactive' : '')}>{statuses[item.status]}</span>
          </div>
          <div className="appointment-details">
            <span><small>خودرو</small><strong>{item.vehicle.brand} {item.vehicle.model}</strong></span>
            <span><small>پلاک</small><strong>{plateLabel(item.vehicle.plate_number)}</strong></span>
            <span><small>تاریخ</small><strong>{formatJalaliDate(item.slot_date)}</strong></span>
            <span><small>ساعت</small><strong>{item.start_time.slice(0, 5)} تا {item.end_time.slice(0, 5)}</strong></span>
          </div>
          {(item.customer_note || item.shop_note || item.cancel_reason) && <div className="appointment-notes">
            {item.customer_note && <p>یادداشت مالک خودرو · {item.customer_note}</p>}
            {item.shop_note && <p>یادداشت تعمیرگاه · {item.shop_note}</p>}
            {item.cancel_reason && item.cancel_reason !== item.shop_note && <p>دلیل لغو · {item.cancel_reason}</p>}
          </div>}
          {item.status === 'BOOKED' && <button className="secondary booking-action" onClick={() => setDialog({ item, type: 'status' })}>تغییر وضعیت</button>}
          {item.status === 'ATTENDED' && <button className="secondary booking-action" onClick={() => setDialog({ item, type: 'review' })}>ثبت نظر برای مالک خودرو</button>}
        </article>;
      })}
      {(!!offset || items.length > 20) && <div className="card-actions">
        <button className="quiet" disabled={!offset} onClick={() => setOffset(offset - 20)}>قبلی</button>
        <button className="quiet" disabled={items.length <= 20} onClick={() => setOffset(offset + 20)}>بعدی</button>
      </div>}
      </div>}
    {dialog && <Modal title={{ history: 'نظرات مالک خودرو', status: 'تغییر وضعیت نوبت', review: 'ثبت نظر' }[dialog.type]} onClose={() => setDialog(null)}>
      {dialog.type === 'history' && <OwnerHistory id={selected.id} />}
      {dialog.type === 'status' && <ChangeStatus shopId={shopId} item={selected}
        onSaved={message => { setNotice(message); setDialog(null); setAttempt(n => n + 1); }} />}
      {dialog.type === 'review' && <ReviewForm appointmentId={selected.id} customerName={selected.customer.first_name + ' ' + selected.customer.last_name}
        onSubmit={async body => { await api.createReview({ ...body, target_type: 'CUSTOMER' }); setDialog(null); setNotice('نظر شما ثبت شد.'); }} />}
    </Modal>}
  </>;
}
