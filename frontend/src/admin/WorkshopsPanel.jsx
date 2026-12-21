import { useState, useEffect } from 'react';
import { Empty } from '../components.jsx';
import { api } from '../api.js';
import { faNumber } from '../utils/formatters.js';
import { ErrorLine, Loading, StatusTag } from './PanelStatus.jsx';

function WorkshopRow({ shop, pending, onToggle }) {
  return <article className="panel-item admin-row">
    <div className="admin-row-head">
      <div>
        <h3>{shop.name}</h3>
        <p className="admin-row-phone" dir="ltr">{shop.phone}</p>
      </div>
      <StatusTag active={shop.is_active} />
    </div>
    {!shop.is_active && shop.deactivation_reason && <p>دلیل غیرفعال‌سازی: {shop.deactivation_reason}</p>}
    <div className="admin-row-actions">
      <button type="button" className={shop.is_active ? 'danger-button' : 'primary'} disabled={pending} onClick={() => onToggle(shop)}>
        {shop.is_active ? 'غیرفعال کردن' : 'فعال کردن'}
      </button>
    </div>
  </article>;
}
export default function WorkshopsPanel() {
  // The public workshop list only returns active shops, so a shop the admin
  // disables is kept in local state. Otherwise its row would vanish from the
  // list and there would be no way to turn it back on from this panel.
  const [state, setState] = useState({ loading: true, error: '', items: [] });
  const [pendingId, setPendingId] = useState(null);
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setState(current => ({ ...current, loading: true, error: '' }));
    api.listWorkshops().then(items => {
      if (cancelled) return;
      setState(current => {
        const retained = current.items.filter(shop => !shop.is_active && !items.some(active => active.id === shop.id));
        return { loading: false, error: '', items: [...items, ...retained] };
      });
    }).catch(failure => {
      if (cancelled) return;
      setState(current => ({ ...current, loading: false, error: failure.message }));
    });
    return () => { cancelled = true; };
  }, [reloadKey]);

  async function toggle(shop) {
    setState(current => ({ ...current, error: '' }));
    let reason = null;
    if (shop.is_active) {
      reason = window.prompt(`دلیل غیرفعال‌سازی «${shop.name}» را وارد کنید:`, '');
      if (reason === null) return;
      reason = reason.trim();
      if (!reason) {
        setState(current => ({ ...current, error: 'برای غیرفعال‌سازی، وارد کردن دلیل الزامی است.' }));
        return;
      }
    }
    setPendingId(shop.id);
    try {
      const updated = shop.is_active
        ? await api.adminDeactivateWorkshop(shop.id, reason)
        : await api.adminActivateWorkshop(shop.id);
      setState(current => ({ ...current, items: current.items.map(item => item.id === updated.id ? updated : item) }));
    } catch (failure) {
      setState(current => ({ ...current, error: failure.message }));
    } finally {
      setPendingId(null);
    }
  }

  const activeCount = state.items.filter(shop => shop.is_active).length;

  return <>
    <ErrorLine>{state.error}</ErrorLine>
    {state.loading ? <Loading /> : state.items.length === 0
      ? <Empty icon="store">تعمیرگاهی ثبت نشده است.</Empty>
      : <>
        <p className="admin-count">{faNumber(activeCount)} تعمیرگاه فعال از {faNumber(state.items.length)}</p>
        <div className="panel-list">{state.items.map(shop => <WorkshopRow key={shop.id} shop={shop} pending={pendingId === shop.id} onToggle={toggle} />)}</div>
      </>}
    <button type="button" className="text-button admin-reload" disabled={state.loading} onClick={() => setReloadKey(key => key + 1)}>به‌روزرسانی فهرست</button>
  </>;
}
