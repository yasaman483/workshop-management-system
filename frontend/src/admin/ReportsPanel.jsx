import { useState, useEffect } from 'react';
import { Empty } from '../components.jsx';
import { api } from '../api.js';
import { faNumber } from '../utils/formatters.js';
import { ErrorLine, Loading } from './PanelStatus.jsx';

const reportLabels = { PENDING: 'در انتظار بررسی', UPHELD: 'تأییدشده', DISMISSED: 'ردشده' };

export default function ReportsPanel() {
  const [status, setStatus] = useState('PENDING');
  const [offset, setOffset] = useState(0);
  const [rows, setRows] = useState([]);
  const [pending, setPending] = useState(false);
  const [loading, setLoading] = useState(true);
  const [attempt, setAttempt] = useState(0);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  useEffect(() => {
    let current = true;
    setLoading(true);
    setError('');
    api.adminReports(status, offset).then(result => {
      if (!current) return;
      if (!result.length && offset) setOffset(offset - 20);
      setRows(result);
    }).catch(failure => { if (current) { setError(failure.message); setRows([]); } })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [status, offset, attempt]);

  async function resolve(event, id) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const decision = data.get('decision');
    setError('');
    setNotice('');
    setPending(true);
    try {
      await api.resolveReport(id, { status: decision, note: data.get('note').trim() || null });
      setNotice(decision === 'UPHELD' ? 'گزارش تأیید و نظر مخفی شد.' : 'گزارش رد شد.');
      setAttempt(n => n + 1);
    } catch (failure) { setError(failure.message); }
    finally { setPending(false); }
  }

  return <>
    <div className="form-stack">
      <label>وضعیت گزارش<select value={status} disabled={pending} onChange={event => {
        setStatus(event.target.value); setOffset(0); setNotice('');
      }}>
        {Object.entries(reportLabels).map(([key, title]) => <option value={key} key={key}>{title}</option>)}
      </select></label>
    </div>
    <ErrorLine>{error}</ErrorLine>
    {notice && <p className="success" role="status">{notice}</p>}
    {loading ? <Loading /> : rows.length === 0 ? !error && <Empty>گزارشی با این وضعیت وجود ندارد.</Empty> :
      <div className="panel-list">{rows.slice(0, 20).map(({ report, review }) =>
        <article className="panel-item admin-row report-row" key={report.id}>
          <div className="admin-row-head">
            <h3>نظر دربارهٔ {review.target_type === 'CUSTOMER' ? 'مالک خودرو' : 'تعمیرگاه'}</h3>
            <span className="tag">{faNumber(review.rating)} از ۵</span>
          </div>
          <p>{review.comment || 'بدون متن'}</p>
          <p><strong>دلیل گزارش</strong> · {report.reason}</p>
          {review.is_hidden && <p>این نظر مخفی است.</p>}
          {report.resolution_note && <p>یادداشت مدیر · {report.resolution_note}</p>}
          {report.status === 'PENDING' && <form className="form-stack" onSubmit={event => resolve(event, report.id)}>
            <label>نتیجهٔ بررسی<select required name="decision" defaultValue="">
              <option value="" disabled>انتخاب تصمیم</option>
              <option value="UPHELD">تأیید گزارش و مخفی کردن نظر</option>
              <option value="DISMISSED">رد گزارش</option>
            </select></label>
            <label>یادداشت مدیر (اختیاری)<textarea name="note" maxLength={2000} /></label>
            <button className="primary" disabled={pending}>ثبت تصمیم نهایی</button>
          </form>}
        </article>)}</div>}
    {(offset > 0 || rows.length > 20) && <div className="admin-row-actions">
      <button className="secondary" disabled={!offset || pending || loading} onClick={() => setOffset(offset - 20)}>قبلی</button>
      <button className="secondary" disabled={rows.length <= 20 || pending || loading} onClick={() => setOffset(offset + 20)}>بعدی</button>
    </div>}
    <button className="text-button admin-reload" disabled={loading || pending} onClick={() => setAttempt(n => n + 1)}>به‌روزرسانی فهرست</button>
  </>;
}
