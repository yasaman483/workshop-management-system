import { useState } from 'react';
import { fourHourSlot, savedSlots, scheduleError } from './schedule.js';

export default function ScheduleForm({ info, onSave }) {
  const previous = savedSlots(info);
  const [starts, setStarts] = useState(() => previous.length
    ? previous.map(slot => slot.start)
    : [fourHourSlot(info.start)?.start || '08:00']);
  const [error, setError] = useState('');
  const needsUpdate = Boolean(info.start && !previous.length);

  function submit(event) {
    event.preventDefault();
    const days = new FormData(event.currentTarget).getAll('days');
    const slots = starts.map(start => fourHourSlot(start) || { start, end: '' });
    const failure = scheduleError(days, slots);
    setError(failure);
    if (!failure) onSave({ days, slots: slots.sort((a, b) => a.start.localeCompare(b.start)) });
  }

  return <form className="form-stack" onSubmit={submit}>
    <fieldset className="days-field">
      <legend>روزهای کاری</legend>
      {['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه'].map(day =>
        <label className="check" key={day}><input type="checkbox" name="days" value={day} defaultChecked={info.days.includes(day)} />{day}</label>)}
    </fieldset>
    <p className="schedule-help">هر بازه ۴ ساعت است؛ ساعت پایان خودکار محاسبه می‌شود. بازه‌ها برای تمام روزهای انتخاب‌شده اعمال می‌شوند.</p>
    {needsUpdate && <p className="schedule-help" role="status">برنامهٔ قبلی ۴ ساعته نبوده؛ لطفاً بازه‌ها را دوباره تنظیم و ذخیره کنید.</p>}
    <div className="schedule-slots">
      {starts.map((start, index) => <fieldset className="schedule-slot" key={index}>
        <legend>بازهٔ {(index + 1).toLocaleString('fa-IR')}</legend>
        <div className="schedule-times">
          <label>ساعت شروع<input type="time" aria-label={`ساعت شروع بازه ${index + 1}`} value={start} min="00:00" max="20:00" required onChange={event => setStarts(starts.map((value, i) => i === index ? event.target.value : value))} /></label>
          <label>ساعت پایان<input type="text" aria-label={`ساعت پایان بازه ${index + 1}`} value={fourHourSlot(start)?.end || ''} readOnly dir="ltr" /></label>
        </div>
        <button type="button" className="danger-button" aria-label={`حذف بازه ${index + 1}`} onClick={() => setStarts(starts.filter((_, i) => i !== index))}>حذف بازه</button>
      </fieldset>)}
    </div>
    <button type="button" className="secondary" disabled={starts.length >= 6} onClick={() => {
      const end = fourHourSlot(starts.at(-1))?.end;
      setStarts([...starts, end && end <= '20:00' ? end : '']);
    }}>افزودن بازهٔ ۴ ساعته</button>
    {error && <p className="error" role="alert">{error}</p>}
    <button className="primary">ذخیره برنامه</button>
  </form>;
}
