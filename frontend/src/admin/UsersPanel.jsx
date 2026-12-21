import { useState, useEffect } from 'react';
import { Empty, Icon } from '../components.jsx';
import { NameFields } from '../panels.jsx';
import { api } from '../api.js';
import { faNumber } from '../utils/formatters.js';
import { ErrorLine, Loading, StatusTag } from './PanelStatus.jsx';

const roleLabels = { CUSTOMER: 'مالک خودرو', SHOP_MANAGER: 'مدیر تعمیرگاه', ADMIN: 'مدیر سامانه' };
function UserRow({ user, currentUserId, pending, onToggle, onSaved }) {
  const [editing, setEditing] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');
  async function save(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setSaving(true);
    setError('');
    try {
      const updated = await api.adminEditUser(user.id, {
        first_name: data.get('first_name').trim(),
        last_name: data.get('last_name').trim(),
      });
      onSaved(updated);
      setEditing(false);
    } catch (failure) { setError(failure.message); }
    finally { setSaving(false); }
  }
  const self = user.id === currentUserId;
  return <article className="panel-item admin-row">
    <div className="admin-row-head">
      <div>
        <h3>{user.first_name} {user.last_name}</h3>
        <p className="admin-row-phone" dir="ltr">{user.phone}</p>
      </div>
      <StatusTag active={user.is_active} />
    </div>
    <p>{roleLabels[user.role] || user.role}{self ? ' · حساب فعلی شما' : ''}</p>
    {editing ? <form className="form-stack" onSubmit={save}>
      <NameFields user={user} />
      <ErrorLine>{error}</ErrorLine>
      <div className="admin-row-actions">
        <button className="primary" disabled={saving}>ذخیرهٔ نام</button>
        <button className="secondary" type="button" disabled={saving} onClick={() => setEditing(false)}>انصراف</button>
      </div>
    </form> : <div className="admin-row-actions">
      {user.role !== 'ADMIN' && <button className="secondary" disabled={pending}
        onClick={() => { setError(''); setEditing(true); }}>ویرایش نام</button>}
      <button
        type="button"
        className={user.is_active ? 'danger-button' : 'primary'}
        disabled={pending || self}
        title={self ? 'حساب خودتان را نمی‌توانید غیرفعال کنید.' : undefined}
        onClick={() => onToggle(user)}
      >
        {user.is_active ? 'غیرفعال کردن' : 'فعال کردن'}
      </button>
    </div>}
  </article>;
}
export default function UsersPanel({ currentUserId }) {
  const [state, setState] = useState({ loading: true, error: '', items: [], total: 0 });
  const [search, setSearch] = useState('');
  const [role, setRole] = useState('');
  const [activeFilter, setActiveFilter] = useState('');
  const [pendingId, setPendingId] = useState(null);
  const [notice, setNotice] = useState('');
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    setState(current => ({ ...current, loading: true, error: '' }));
    api.adminUsers({
      search,
      role,
      isActive: activeFilter === '' ? undefined : activeFilter === 'active',
    }).then(data => {
      if (cancelled) return;
      setState({ loading: false, error: '', items: data.items, total: data.total });
    }).catch(failure => {
      if (cancelled) return;
      setState({ loading: false, error: failure.message, items: [], total: 0 });
    });
    return () => { cancelled = true; };
  }, [search, role, activeFilter, reloadKey]);

  async function toggle(user) {
    setPendingId(user.id);
    setNotice('');
    setState(current => ({ ...current, error: '' }));
    try {
      const updated = user.is_active ? await api.adminDeactivateUser(user.id) : await api.adminActivateUser(user.id);
      setState(current => ({ ...current, items: current.items.map(item => item.id === updated.id ? { ...item, ...updated } : item) }));
      setNotice(user.is_active ? `حساب ${user.first_name} ${user.last_name} غیرفعال شد.` : `حساب ${user.first_name} ${user.last_name} فعال شد.`);
    } catch (failure) {
      setState(current => ({ ...current, error: failure.message }));
    } finally {
      setPendingId(null);
    }
  }

  return <>
    <div className="admin-filters">
      <label className="admin-search"><Icon name="search" /><input value={search} onChange={event => setSearch(event.target.value)} placeholder="جستجوی نام یا شماره تلفن" aria-label="جستجوی کاربر" /></label>
      <div className="admin-filter-row">
        <select value={role} onChange={event => setRole(event.target.value)} aria-label="نقش کاربر">
          <option value="">همه نقش‌ها</option>
          <option value="CUSTOMER">مالک خودرو</option>
          <option value="SHOP_MANAGER">مدیر تعمیرگاه</option>
          <option value="ADMIN">مدیر سامانه</option>
        </select>
        <select value={activeFilter} onChange={event => setActiveFilter(event.target.value)} aria-label="وضعیت حساب">
          <option value="">همه وضعیت‌ها</option>
          <option value="active">فعال</option>
          <option value="inactive">غیرفعال</option>
        </select>
      </div>
    </div>
    {notice && <p className="success" role="status">{notice}</p>}
    <ErrorLine>{state.error}</ErrorLine>
    {state.loading ? <Loading /> : state.items.length === 0
      ? <Empty icon="users">کاربری با این فیلترها پیدا نشد.</Empty>
      : <>
        <p className="admin-count">{faNumber(state.total)} کاربر</p>
        <div className="panel-list">{state.items.map(user => <UserRow key={user.id} user={user} currentUserId={currentUserId} pending={pendingId === user.id} onToggle={toggle}
          onSaved={updated => {
            setState(current => ({ ...current, items: current.items.map(item => item.id === updated.id ? { ...item, ...updated } : item) }));
            setNotice('نام کاربر تغییر کرد.');
          }} />)}</div>
      </>}
    <button type="button" className="text-button admin-reload" disabled={state.loading} onClick={() => setReloadKey(key => key + 1)}>به‌روزرسانی فهرست</button>
  </>;
}
