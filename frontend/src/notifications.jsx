import { useCallback, useEffect, useState } from 'react';
import { Empty, Icon } from './components.jsx';
import { api } from './api.js';

const notificationIcons = {
  APPOINTMENT_BOOKED: 'calendarCheck',
  APPOINTMENT_RESCHEDULED: 'calendar',
  APPOINTMENT_CANCELLED: 'close',
  APPOINTMENT_STATUS_CHANGED: 'document',
  APPOINTMENT_REMINDER: 'bell',
  SYSTEM: 'alert',
};

const persianDate = new Intl.DateTimeFormat('fa-IR-u-ca-persian', {
  year: 'numeric', month: 'long', day: 'numeric', hour: '2-digit', minute: '2-digit',
});

function formatTimestamp(value) {
  if (!value) return '';
  try {
    return persianDate.format(new Date(value));
  } catch {
    return '';
  }
}

export function NotificationBell({ unreadCount = 0 }) {
  return <span className="notification-bell" aria-hidden="true">
    <Icon name="bell" />
    {unreadCount > 0 && <span className="notification-badge">{unreadCount > 99 ? '۹۹+' : unreadCount.toLocaleString('fa-IR')}</span>}
  </span>;
}

export function useNotifications(enabled = true) {
  const [items, setItems] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [nextBeforeId, setNextBeforeId] = useState(null);

  const loadCount = useCallback(() => {
    if (!enabled) return;
    api.unreadNotificationCount()
      .then(data => setUnreadCount(data.unread_count ?? 0))
      .catch(() => setUnreadCount(0));
  }, [enabled]);

  const loadList = useCallback(() => {
    if (!enabled) return;
    setLoading(true);
    setError('');
    api.notifications({ limit: 20 })
      .then(data => {
        setItems(data.items ?? []);
        setNextBeforeId(data.next_before_id ?? null);
      })
      .catch(failure => setError(failure.message))
      .finally(() => setLoading(false));
  }, [enabled]);

  const loadMore = useCallback(() => {
    if (!enabled || !nextBeforeId || loading) return;
    setLoading(true);
    setError('');
    api.notifications({ limit: 20, beforeId: nextBeforeId })
      .then(data => {
        setItems(current => [...current, ...(data.items ?? [])]);
        setNextBeforeId(data.next_before_id ?? null);
      })
      .catch(failure => setError(failure.message))
      .finally(() => setLoading(false));
  }, [enabled, nextBeforeId, loading]);

  const markRead = useCallback(id => {
    const current = items.find(item => item.id === id);
    if (!current || current.is_read) return Promise.resolve(current);
    return api.markNotificationRead(id)
      .then(updated => {
        setItems(list => list.map(item => (item.id === id ? updated : item)));
        setUnreadCount(count => Math.max(0, count - 1));
        return updated;
      })
      .catch(failure => {
        setError(failure.message);
        throw failure;
      });
  }, [items]);

  useEffect(() => {
    if (!enabled) return;
    loadCount();
    const timer = setInterval(() => { if (!document.hidden) loadCount(); }, 60000);
    window.addEventListener('focus', loadCount);
    return () => { clearInterval(timer); window.removeEventListener('focus', loadCount); };
  }, [enabled, loadCount]);

  return { items, unreadCount, loading, error, nextBeforeId, loadCount, loadList, loadMore, markRead };
}

export function NotificationList({ items, loading, error, nextBeforeId, onLoadMore, onMarkRead, onRetry }) {
  if (loading && !items.length) return <p role="status">در حال دریافت اعلان‌ها…</p>;
  if (error) return <div className="vehicle-error">
    <p className="error" role="alert">{error}</p>
    <button type="button" className="secondary" onClick={onRetry}>دریافت دوبارهٔ اعلان‌ها</button>
  </div>;
  if (!items.length) return <Empty icon="bell">اعلان جدیدی ندارید.</Empty>;
  return <div className="notification-list">
    {items.map(item => <article key={item.id} className={`notification-item${item.is_read ? ' is-read' : ''}`}>
      <button type="button" className="notification-main" onClick={() => onMarkRead(item.id)} aria-label={`خواندن اعلان: ${item.title}`}>
        <span className="notification-icon"><Icon name={notificationIcons[item.type] || 'bell'} /></span>
        <span className="notification-copy">
          <strong>{item.title}</strong>
          <span>{item.body}</span>
          <small>{formatTimestamp(item.created_at)}</small>
        </span>
        {!item.is_read && <span className="notification-dot" aria-label="خوانده‌نشده" />}
      </button>
    </article>)}
    {nextBeforeId && <button type="button" className="secondary notification-more" disabled={loading} onClick={onLoadMore}>
      {loading ? 'در حال دریافت…' : 'نمایش اعلان‌های بیشتر'}
    </button>}
  </div>;
}

export default function Notifications({ source }) {
  const { items, loading, error, nextBeforeId, loadList, loadMore, markRead } = source;
  useEffect(() => { loadList(); }, [loadList]);
  return <NotificationList
    items={items}
    loading={loading}
    error={error}
    nextBeforeId={nextBeforeId}
    onLoadMore={loadMore}
    onMarkRead={id => { markRead(id).catch(() => {}); }}
    onRetry={loadList}
  />;
}
