import { useState } from 'react';

export const WEEKDAYS = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه'];
const minutes = time => Number(time.slice(0, 2)) * 60 + Number(time.slice(3, 5));
const clock = value => String(Math.floor(value / 60)).padStart(2, '0') + ':' + String(value % 60).padStart(2, '0');
const endTime = (start, close) => start && close ? clock(Math.min(minutes(start) + 240, minutes(close))) : '';

// Fill the first gap, including an optional short interval at closing time.
function nextSlot(day) {
  let start = day.open_time;
  if (!start || !day.close_time) return null;
  for (const slot of [...day.slots].sort((a, b) => a.start_time.localeCompare(b.start_time))) {
    if (minutes(slot.start_time) - minutes(start) >= 240) break;
    if (slot.end_time > start) start = slot.end_time;
  }
  return start < day.close_time ? { start_time: start, end_time: endTime(start, day.close_time), capacity: 1 } : null;
}

function DayEditor({ weekday, day, onChange }) {
  const name = WEEKDAYS[weekday];
  const next = day && nextSlot(day);
  function changeHours(field, value) {
    const changed = { ...day, [field]: value };
    changed.slots = day.slots.map(slot => ({ ...slot, end_time: endTime(slot.start_time, changed.close_time) }));
    onChange(changed);
  }
  function changeSlot(index, values) {
    onChange({ ...day, slots: day.slots.map((slot, i) => i === index ? { ...slot, ...values } : slot) });
  }
  return <article className="card weekly-day">
    <div className="day-head">
      <label className="day-switch"><input type="checkbox" checked={Boolean(day)} onChange={event => onChange(event.target.checked
        ? { weekday, open_time: '08:00', close_time: '16:00', slots: [] } : null)} />{name}</label>
      {day ? <>
        <label>شروع کار<input required type="time" value={day.open_time} onChange={e => changeHours('open_time', e.target.value)} /></label>
        <label>پایان کار<input required type="time" value={day.close_time} onChange={e => changeHours('close_time', e.target.value)} /></label>
      </> : <small>تعطیل</small>}
    </div>
    {day && <>
      {day.slots.map((slot, index) => <div key={index} className="slot-line">
        <label>شروع بازه<input type="time" required value={slot.start_time} onChange={e => changeSlot(index, {
          start_time: e.target.value, end_time: endTime(e.target.value, day.close_time),
        })} /></label>
        <label>پایان بازه<output dir="ltr">{slot.end_time || '—'}</output></label>
        <label>ظرفیت<input type="number" min="1" max="32767" required value={slot.capacity}
          onChange={e => changeSlot(index, { capacity: e.target.value })} /></label>
        <button type="button" className="quiet remove-range" onClick={() => onChange({ ...day, slots: day.slots.filter((_, i) => i !== index) })}>حذف بازه</button>
      </div>)}
      {next && <button className="secondary" type="button" onClick={() => onChange({ ...day, slots: [...day.slots, next].sort((a, b) => a.start_time.localeCompare(b.start_time)) })}>
        افزودن بازه از {next.start_time} تا {next.end_time}
      </button>}
    </>}
  </article>;
}

export function WeeklySchedule({ days, onSave }) {
  const [draft, setDraft] = useState(days);
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  async function save(event) {
    event.preventDefault();
    const payload = [];
    for (const day of draft) {
      const slots = [...day.slots].sort((a, b) => a.start_time.localeCompare(b.start_time));
      if (day.close_time <= day.open_time || slots.some((slot, i) =>
        slot.start_time < (i ? slots[i - 1].end_time : day.open_time) || slot.start_time >= day.close_time)) {
        setError('ساعت کاری و تداخل بازه‌های ' + WEEKDAYS[day.weekday] + ' را بررسی کنید.');
        return;
      }
      payload.push({ ...day, slots: slots.map(slot => ({ ...slot, capacity: Number(slot.capacity) })) });
    }
    setError('');
    setPending(true);
    try { await onSave(payload); setDraft(payload); }
    catch (failure) { setError(failure.message); }
    finally { setPending(false); }
  }
  return <form className="week-editor" onSubmit={save}>
    <h2>برنامهٔ کاری هفتگی</h2>
    <p>بازه‌ها چهار ساعته‌اند. بازهٔ آخر تا پایان ساعت کاری ادامه دارد و می‌تواند کوتاه‌تر باشد. تغییر برنامه روی نوبت‌های تقویمی قبلی اثر ندارد.</p>
    <fieldset disabled={pending}>
      {WEEKDAYS.map((name, weekday) => <DayEditor key={weekday} weekday={weekday}
        day={draft.find(day => day.weekday === weekday)}
        onChange={updated => {
          const rest = draft.filter(day => day.weekday !== weekday);
          setDraft(updated ? [...rest, updated] : rest);
          setError('');
        }} />)}
    </fieldset>
    {error && <p className="error" role="alert">{error}</p>}
    <button className="primary" disabled={pending}>{pending ? 'در حال ذخیره…' : 'ذخیرهٔ برنامهٔ کاری'}</button>
  </form>;
}
