import { useEffect, useState } from 'react';
import { Empty, Icon } from './components.jsx';
import { api } from './api.js';
import { useSession } from './session.jsx';

const persianDate = new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
  year: 'numeric', month: 'long', day: 'numeric',
});

const faNumber = value => Number(value).toLocaleString('fa-IR');
const faRating = value => Number(value ?? 0).toLocaleString('fa-IR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });

function formatReviewDate(value) {
  if (!value) return '';
  try { return persianDate.format(new Date(value)); } catch { return ''; }
}

export function RatingStars({ value = 0, onChange, disabled = false, label = 'امتیاز' }) {
  const [hover, setHover] = useState(0);
  const display = hover || value;
  return <div className="rating-stars" role="radiogroup" aria-label={label}>
    {[1, 2, 3, 4, 5].map(star => <button
      key={star}
      type="button"
      role="radio"
      aria-checked={value === star}
      aria-label={`${faNumber(star)} ستاره`}
      disabled={disabled}
      className={`rating-star${star <= display ? ' is-filled' : ''}`}
      onMouseEnter={() => setHover(star)}
      onMouseLeave={() => setHover(0)}
      onClick={() => onChange?.(star)}
    >★</button>)}
  </div>;
}

export function RatingSummary({ rating, loading }) {
  if (loading) return <p className="muted" role="status">در حال دریافت امتیاز…</p>;
  if (!rating || !rating.review_count) return <p className="muted">هنوز امتیازی ثبت نشده است.</p>;
  return <div className="rating-summary">
    <strong className="rating-average">{faRating(rating.average_rating)}</strong>
    <div>
      <RatingStars value={Math.round(rating.average_rating)} disabled label="میانگین امتیاز" />
      <small className="muted">{faNumber(rating.review_count)} نظر</small>
    </div>
  </div>;
}

export function ReviewList({ reviews, loading, error, onRetry, onReport, reportingId = null }) {
  const [reporting, setReporting] = useState(null);
  const [reason, setReason] = useState('');
  if (loading) return <p role="status">در حال دریافت نظرها…</p>;
  if (error) return <div className="vehicle-error">
    <p className="error" role="alert">{error}</p>
    <button type="button" className="secondary" onClick={onRetry}>دریافت دوبارهٔ نظرها</button>
  </div>;
  if (!reviews.length) return <Empty icon="document">هنوز نظری ثبت نشده است.</Empty>;
  return <div className="review-list">
    {reviews.map((review, index) => <article key={review.id ?? index} className="review-item">
      <header>
        <RatingStars value={review.rating} disabled label={`امتیاز ${faNumber(review.rating)} از ۵`} />
        <small>{formatReviewDate(review.created_at)}</small>
      </header>
      {review.workshop_name && <strong>{review.workshop_name}</strong>}
      {review.comment && <p>{review.comment}</p>}
      {onReport && (reporting === review.id
        ? <form className="review-report-form" onSubmit={event => {
          event.preventDefault();
          onReport?.(review.id, reason.trim()).then(() => { setReporting(null); setReason(''); }).catch(() => {});
        }}>
          <input value={reason} onChange={event => setReason(event.target.value)} maxLength={500} placeholder="دلیل گزارش" aria-label="دلیل گزارش" autoFocus />
          <button type="submit" className="primary" disabled={!reason.trim() || reportingId === review.id}>ثبت گزارش</button>
          <button type="button" className="secondary" onClick={() => { setReporting(null); setReason(''); }}>انصراف</button>
        </form>
        : <button type="button" className="text-button review-report-open" onClick={() => setReporting(review.id)}>گزارش این نظر</button>)}
    </article>)}
  </div>;
}

export function ReviewForm({ appointmentId, shopName, onSubmit, customerName }) {
  const [rating, setRating] = useState(0);
  const [comment, setComment] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  return <form className="form-stack review-form" onSubmit={event => {
    event.preventDefault();
    if (!rating) { setError('یک امتیاز از ۱ تا ۵ انتخاب کنید.'); return; }
    setPending(true);
    setError('');
    onSubmit?.({ appointment_id: appointmentId, rating, comment: comment.trim() || null })
      .catch(failure => setError(failure.message))
      .finally(() => setPending(false));
  }}>
    {customerName && <p>نظر دربارهٔ {customerName}</p>}
    {shopName && <p className="muted">تجربهٔ خود از <strong>{shopName}</strong> را ثبت کنید.</p>}
    <div>
      <span className="review-label">امتیاز شما</span>
      <RatingStars value={rating} onChange={setRating} disabled={pending} />
    </div>
    <label>نظر شما (اختیاری)
      <textarea value={comment} onChange={event => setComment(event.target.value)} maxLength={2000} rows={3} placeholder={customerName ? "تجربهٔ خود از این مراجعه را بنویسید…" : "چند جمله دربارهٔ کیفیت خدمت…"} />
    </label>
    {error && <p className="error" role="alert">{error}</p>}
    <button type="submit" className="primary" disabled={pending || !rating}>{pending ? 'در حال ثبت…' : 'ثبت نظر'}</button>
  </form>;
}

export default function WorkshopReviews({ workshopId }) {
  const session = useSession();
  const [attempt, setAttempt] = useState(0);
  const [reportError, setReportError] = useState('');
  const [rating, setRating] = useState(null);
  const [reviews, setReviews] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [reportingId, setReportingId] = useState(null);
  const [notice, setNotice] = useState('');

  useEffect(() => {
    if (!workshopId) return;
    let current = true;
    setLoading(true);
    setError('');
    Promise.all([api.workshopRating(workshopId), api.workshopReviews(workshopId)])
      .then(([ratingData, reviewList]) => {
        if (!current) return;
        setRating(ratingData);
        setReviews(reviewList);
      })
      .catch(failure => { if (current) setError(failure.message); })
      .finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [workshopId, attempt]);

  async function report(reviewId, reason) {
    setReportError('');
    setReportingId(reviewId);
    try {
      await api.reportReview(reviewId, reason);
      setNotice('گزارش شما ثبت شد و در انتظار بررسی است.');
    } catch (failure) { setReportError(failure.message); throw failure; } finally {
      setReportingId(null);
    }
  }

  return <>
    <RatingSummary rating={rating} loading={loading} />
    {notice && <p className="success" role="status">{notice}</p>}
    {reportError && <p className="error" role="alert">{reportError}</p>}
    <ReviewList reviews={reviews} loading={loading} error={error} onRetry={() => setAttempt(n => n + 1)} reportingId={reportingId} onReport={session?.user ? report : undefined} />
  </>;
}
