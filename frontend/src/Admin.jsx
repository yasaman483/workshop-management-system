import { useCallback, useEffect, useMemo, useState } from 'react';
import { Dashboard, Empty, Icon, Modal, QuickAction, SectionTitle } from './components.jsx';
import Notifications, { useNotifications } from './notifications.jsx';
import { AccountPanel, NameFields } from './panels.jsx';
import { faNumber } from './Customer.jsx';
import { useSession } from './session.jsx';
import { api } from './api.js';
import './dashboard.css';

const roleLabels = { CUSTOMER: 'مالک خودرو', SHOP_MANAGER: 'مدیر تعمیرگاه', ADMIN: 'مدیر سامانه' };
const vehicleTypeLabels = { CAR: 'سواری', SUV: 'شاسی‌بلند', PICKUP: 'وانت', VAN: 'ون', MOTORCYCLE: 'موتورسیکلت', TRUCK: 'کامیون' };
const titles = {
  users: 'مدیریت کاربران',
  reports: 'رسیدگی به گزارش نظرات',
  workshops: 'مدیریت تعمیرگاه‌ها',
  categories: 'دسته‌بندی و تخصص‌ها',
  management: 'مدیریت سامانه',
  admins: 'افزودن ادمین جدید',
  notifications: 'اعلان‌ها',
  profile: 'حساب مدیر',
};

function Loading({ children = 'در حال دریافت اطلاعات…' }) {
  return <p className="empty" role="status">{children}</p>;
}

function ErrorLine({ children }) {
  return children ? <p className="error" role="alert">{children}</p> : null;
}

function StatusTag({ active, activeLabel = 'فعال', inactiveLabel = 'غیرفعال' }) {
  return <span className={`tag${active ? '' : ' tag-inactive'}`}>{active ? activeLabel : inactiveLabel}</span>;
}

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

function UsersPanel({ currentUserId }) {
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

function WorkshopsPanel() {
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

function SpecialtyRow({ specialty, pending, onSave, onDelete }) {
  const [editing, setEditing] = useState(false);
  const [name, setName] = useState(specialty.name);

  async function submit(event) {
    event.preventDefault();
    const trimmed = name.trim();
    if (!trimmed || trimmed === specialty.name) { setEditing(false); setName(specialty.name); return; }
    const ok = await onSave(specialty, { name: trimmed });
    if (ok) setEditing(false);
  }

  return <article className="panel-item admin-row">
    {editing
      ? <form className="admin-inline-form" onSubmit={submit}>
        <input value={name} onChange={event => setName(event.target.value)} aria-label="نام تخصص" autoFocus />
        <button type="submit" className="primary" disabled={pending}>ذخیره</button>
        <button type="button" className="secondary" disabled={pending} onClick={() => { setEditing(false); setName(specialty.name); }}>انصراف</button>
      </form>
      : <>
        <div className="admin-row-head">
          <h3>{specialty.name}</h3>
          <StatusTag active={specialty.is_active} />
        </div>
        <div className="admin-row-actions">
          <button type="button" className="secondary" disabled={pending} onClick={() => setEditing(true)}>ویرایش نام</button>
          <button type="button" className="secondary" disabled={pending} onClick={() => onSave(specialty, { is_active: !specialty.is_active })}>{specialty.is_active ? 'غیرفعال' : 'فعال'}</button>
          <button type="button" className="danger-button" disabled={pending} onClick={() => onDelete(specialty)}>حذف</button>
        </div>
      </>}
  </article>;
}

function BrandRow({ brand, models, pending, onAddModel, onDeleteBrand, onDeleteModel }) {
  const [name, setName] = useState('');
  const [type, setType] = useState('CAR');

  async function submit(event) {
    event.preventDefault();
    const trimmed = name.trim();
    if (!trimmed) return;
    if (await onAddModel(brand, { name: trimmed, vehicle_type: type })) setName('');
  }

  return <article className="panel-item admin-row">
    <div className="admin-row-head">
      <h3>{brand.name}</h3>
      <span className="tag">{faNumber(models.length)} مدل</span>
    </div>
    {models.length > 0 && <ul className="admin-model-list">{models.map(model => <li key={model.id}>
      <span>{model.name} <small>({vehicleTypeLabels[model.vehicle_type] || model.vehicle_type})</small></span>
      <button type="button" className="danger-button" disabled={pending} onClick={() => onDeleteModel(model)}>حذف مدل</button>
    </li>)}</ul>}
    <form className="admin-inline-form" onSubmit={submit}>
      <input value={name} onChange={event => setName(event.target.value)} placeholder="نام مدل جدید" aria-label={`مدل جدید برای ${brand.name}`} />
      <select value={type} onChange={event => setType(event.target.value)} aria-label="نوع خودرو">
        {Object.entries(vehicleTypeLabels).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
      </select>
      <button type="submit" className="primary" disabled={pending || !name.trim()}>افزودن مدل</button>
    </form>
    <div className="admin-row-actions">
      <button type="button" className="danger-button" disabled={pending} onClick={() => onDeleteBrand(brand)}>حذف برند</button>
    </div>
  </article>;
}

function CategoriesPanel() {
  const [specialties, setSpecialties] = useState({ loading: true, error: '', items: [] });
  const [brands, setBrands] = useState({ loading: true, error: '', items: [], models: {} });
  const [notice, setNotice] = useState('');
  const [pendingKey, setPendingKey] = useState('');
  const [specialtyName, setSpecialtyName] = useState('');
  const [brandName, setBrandName] = useState('');
  const [reloadKey, setReloadKey] = useState(0);

  useEffect(() => {
    let cancelled = false;
    Promise.all([api.adminSpecialties(), api.listBrands()])
      .then(async ([specialtyItems, brandItems]) => {
        if (cancelled) return;
        setSpecialties({ loading: false, error: '', items: specialtyItems });
        setBrands(current => ({ ...current, loading: false, error: '', items: brandItems }));
        const modelPairs = await Promise.all(brandItems.map(async brand => {
          try { return [brand.id, await api.listModels(brand.id)]; } catch { return [brand.id, []]; }
        }));
        if (cancelled) return;
        setBrands(current => ({ ...current, models: { ...current.models, ...Object.fromEntries(modelPairs) } }));
      })
      .catch(failure => {
        if (cancelled) return;
        setSpecialties(current => ({ ...current, loading: false, error: failure.message }));
        setBrands(current => ({ ...current, loading: false, error: failure.message }));
      });
    return () => { cancelled = true; };
  }, [reloadKey]);

  async function saveSpecialty(specialty, body) {
    setPendingKey(`specialty-${specialty.id}`);
    setNotice('');
    try {
      const updated = await api.adminUpdateSpecialty(specialty.id, body);
      setSpecialties(current => ({ ...current, items: current.items.map(item => item.id === updated.id ? updated : item) }));
      setNotice(`تخصص «${updated.name}» به‌روز شد.`);
      return true;
    } catch (failure) {
      setSpecialties(current => ({ ...current, error: failure.message }));
      return false;
    } finally { setPendingKey(''); }
  }

  async function deleteSpecialty(specialty) {
    if (!window.confirm(`تخصص «${specialty.name}» حذف شود؟`)) return;
    setPendingKey(`specialty-${specialty.id}`);
    setNotice('');
    try {
      await api.adminDeleteSpecialty(specialty.id);
      setSpecialties(current => ({ ...current, items: current.items.filter(item => item.id !== specialty.id) }));
      setNotice(`تخصص «${specialty.name}» حذف شد.`);
    } catch (failure) {
      setSpecialties(current => ({ ...current, error: failure.message }));
    } finally { setPendingKey(''); }
  }

  async function addSpecialty(event) {
    event.preventDefault();
    const name = specialtyName.trim();
    if (!name) return;
    setPendingKey('specialty-new');
    setNotice('');
    try {
      const created = await api.adminCreateSpecialty(name);
      setSpecialties(current => ({ ...current, items: [...current.items, created] }));
      setSpecialtyName('');
      setNotice(`تخصص «${created.name}» اضافه شد.`);
    } catch (failure) {
      setSpecialties(current => ({ ...current, error: failure.message }));
    } finally { setPendingKey(''); }
  }

  async function addModel(brand, body) {
    setPendingKey(`brand-${brand.id}`);
    setNotice('');
    try {
      const created = await api.adminCreateModel(brand.id, body);
      setBrands(current => ({ ...current, models: { ...current.models, [brand.id]: [...(current.models[brand.id] || []), created] } }));
      setNotice(`مدل «${created.name}» برای ${brand.name} اضافه شد.`);
      return true;
    } catch (failure) {
      setBrands(current => ({ ...current, error: failure.message }));
      return false;
    } finally { setPendingKey(''); }
  }

  async function deleteModel(model) {
    if (!window.confirm(`مدل «${model.name}» حذف شود؟`)) return;
    setPendingKey(`model-${model.id}`);
    setNotice('');
    try {
      await api.adminDeleteModel(model.id);
      setBrands(current => ({
        ...current,
        models: Object.fromEntries(Object.entries(current.models).map(([brandId, list]) => [brandId, list.filter(item => item.id !== model.id)])),
      }));
      setNotice(`مدل «${model.name}» حذف شد.`);
    } catch (failure) {
      setBrands(current => ({ ...current, error: failure.message }));
    } finally { setPendingKey(''); }
  }

  async function deleteBrand(brand) {
    if (!window.confirm(`برند «${brand.name}» حذف شود؟`)) return;
    setPendingKey(`brand-${brand.id}`);
    setNotice('');
    try {
      await api.adminDeleteBrand(brand.id);
      setBrands(current => ({ ...current, items: current.items.filter(item => item.id !== brand.id) }));
      setNotice(`برند «${brand.name}» حذف شد.`);
    } catch (failure) {
      setBrands(current => ({ ...current, error: failure.message }));
    } finally { setPendingKey(''); }
  }

  async function addBrand(event) {
    event.preventDefault();
    const name = brandName.trim();
    if (!name) return;
    setPendingKey('brand-new');
    setNotice('');
    try {
      const created = await api.adminCreateBrand(name);
      setBrands(current => ({ ...current, items: [...current.items, created], models: { ...current.models, [created.id]: [] } }));
      setBrandName('');
      setNotice(`برند «${created.name}» اضافه شد.`);
    } catch (failure) {
      setBrands(current => ({ ...current, error: failure.message }));
    } finally { setPendingKey(''); }
  }

  return <>
    {notice && <p className="success" role="status">{notice}</p>}
    <SectionTitle>تخصص‌های تعمیرگاه</SectionTitle>
    <form className="admin-inline-form" onSubmit={addSpecialty}>
      <input value={specialtyName} onChange={event => setSpecialtyName(event.target.value)} placeholder="نام تخصص جدید" aria-label="نام تخصص جدید" maxLength={80} />
      <button type="submit" className="primary" disabled={pendingKey === 'specialty-new' || !specialtyName.trim()}>افزودن تخصص</button>
    </form>
    <ErrorLine>{specialties.error}</ErrorLine>
    {specialties.loading ? <Loading /> : specialties.items.length === 0
      ? <Empty icon="wrench">تخصصی ثبت نشده است.</Empty>
      : <div className="panel-list">{specialties.items.map(specialty => <SpecialtyRow key={specialty.id} specialty={specialty} pending={pendingKey === `specialty-${specialty.id}`} onSave={saveSpecialty} onDelete={deleteSpecialty} />)}</div>}

    <SectionTitle>برندها و مدل‌های خودرو</SectionTitle>
    <form className="admin-inline-form" onSubmit={addBrand}>
      <input value={brandName} onChange={event => setBrandName(event.target.value)} placeholder="نام برند جدید" aria-label="نام برند جدید" maxLength={60} />
      <button type="submit" className="primary" disabled={pendingKey === 'brand-new' || !brandName.trim()}>افزودن برند</button>
    </form>
    <ErrorLine>{brands.error}</ErrorLine>
    {brands.loading ? <Loading /> : brands.items.length === 0
      ? <Empty icon="car">برندی ثبت نشده است.</Empty>
      : <div className="panel-list">{brands.items.map(brand => <BrandRow key={brand.id} brand={brand} models={brands.models[brand.id] || []} pending={pendingKey === `brand-${brand.id}` || pendingKey.startsWith('model-')} onAddModel={addModel} onDeleteBrand={deleteBrand} onDeleteModel={deleteModel} />)}</div>}
    <button type="button" className="text-button admin-reload" disabled={specialties.loading || brands.loading} onClick={() => setReloadKey(key => key + 1)}>به‌روزرسانی فهرست‌ها</button>
  </>;
}

function AdminsPanel({ onCreated }) {
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setPending(true);
    setError('');
    setNotice('');
    try {
      const created = await api.createAdmin({
        first_name: String(data.get('firstName')).trim(),
        last_name: String(data.get('lastName')).trim(),
        phone: String(data.get('phone')).trim(),
        password: String(data.get('password')),
      });
      setNotice(`ادمین «${created.first_name} ${created.last_name}» با موفقیت ایجاد شد.`);
      form.reset();
      onCreated?.(created);
    } catch (failure) {
      setError(failure.message);
    } finally { setPending(false); }
  }

  return <form className="form-stack" onSubmit={submit}>
    <label>نام<input name="firstName" autoComplete="given-name" required maxLength={60} /></label>
    <label>نام خانوادگی<input name="lastName" autoComplete="family-name" required maxLength={60} /></label>
    <label>شماره تلفن<input name="phone" type="tel" inputMode="tel" autoComplete="tel" placeholder="09123456789" required /></label>
    <label>رمز عبور<input name="password" type="password" autoComplete="new-password" minLength={8} maxLength={64} required /></label>
    <button className="primary" type="submit" disabled={pending}>{pending ? 'در حال ایجاد…' : 'افزودن ادمین جدید'}</button>
    <ErrorLine>{error}</ErrorLine>
    {notice && <p className="success" role="status">{notice}</p>}
  </form>;
}

const reportLabels = { PENDING: 'در انتظار بررسی', UPHELD: 'تأییدشده', DISMISSED: 'ردشده' };

function ReportsPanel() {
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

export default function Admin() {
  const notifications = useNotifications();
  const [modal, setModal] = useState(null);
  const [counts, setCounts] = useState({ users: 0, activeWorkshops: 0, activeSpecialties: 0, createdAdmins: 0 });
  const { user } = useSession();

  const loadCounts = useCallback(() => {
    let cancelled = false;
    api.adminUsers({ page: 1, page_size: 1 }).then(data => {
      if (!cancelled) setCounts(current => ({ ...current, users: data.total }));
    }).catch(() => {});
    api.listWorkshops().then(items => {
      if (!cancelled) setCounts(current => ({ ...current, activeWorkshops: items.length }));
    }).catch(() => {});
    api.adminSpecialties({ isActive: true }).then(items => {
      if (!cancelled) setCounts(current => ({ ...current, activeSpecialties: items.length }));
    }).catch(() => {});
    return () => { cancelled = true; };
  }, []);

  useEffect(() => loadCounts(), [loadCounts]);

  const stats = useMemo(() => [
    [counts.users, 'کل کاربران', 'users'],
    [counts.activeWorkshops, 'تعمیرگاه‌های فعال', 'store'],
    [counts.activeSpecialties, 'تخصص‌های فعال', 'wrench'],
    [counts.createdAdmins, 'ادمین‌های جدید این نشست', 'shield'],
  ], [counts]);

  function action(id) { setModal(id === 'home' ? null : id); }
  function closeModal() { setModal(null); loadCounts(); }

  return <Dashboard role="admin" unreadCount={notifications.unreadCount} active={['users', 'workshops', 'management'].includes(modal) ? modal : 'home'} onAction={action}>
    <section className="management-banner"><div><h1>مدیریت یکپارچه مکامن</h1><p>کاربران، مراکز خدماتی و دسته‌بندی‌ها را در یک محیط مدیریت کنید.</p></div><span className="icon-circle"><Icon name="shield" /></span></section>
    <SectionTitle>نمای کلی سامانه</SectionTitle>
    <div className="stats-grid">{stats.map(([count, label, icon]) => <article className="card stat" key={label}><div className="stat-label"><span>{label}</span><span className="icon-circle"><Icon name={icon} /></span></div><strong>{faNumber(count)}</strong></article>)}</div>
    <SectionTitle>دسترسی سریع</SectionTitle>
    <div className="quick-grid">
      <QuickAction icon="users" onClick={() => action('users')}>مدیریت کاربران</QuickAction>
      <QuickAction icon="store" onClick={() => action('workshops')}>مدیریت تعمیرگاه‌ها</QuickAction>
      <QuickAction icon="wrench" onClick={() => action('categories')}>دسته‌بندی و تخصص‌ها</QuickAction>
      <QuickAction icon="plus" onClick={() => action('admins')}>افزودن ادمین جدید</QuickAction>
    </div>
    <SectionTitle>نیازمند رسیدگی</SectionTitle>
    <article className="card review-card"><span className="icon-circle"><Icon name="document" /></span>
      <div><h3>گزارش نظرات</h3><p>بررسی نظرات گزارش‌شده دربارهٔ تعمیرگاه‌ها و مالکان خودرو</p></div>
      <button className="secondary" onClick={() => action('reports')}>بررسی</button>
    </article>
    <article className="card review-card"><span className="icon-circle"><Icon name="alert" /></span><div><h3>{faNumber(counts.users)} کاربر ثبت‌شده</h3><p>فعال یا غیرفعال کردن حساب‌ها و بررسی دسترسی‌ها</p></div><button className="secondary" onClick={() => action('users')}>بررسی</button></article>
    {modal && <Modal title={titles[modal]} onClose={closeModal}>
      {modal === 'users' && <UsersPanel currentUserId={user.id} />}
      {modal === 'workshops' && <WorkshopsPanel />}
      {modal === 'categories' && <CategoriesPanel />}
      {modal === 'notifications' && <Notifications source={notifications} />}
      {modal === 'reports' && <ReportsPanel />}
      {modal === 'profile' && <AccountPanel />}
      {modal === 'management' && <div className="form-stack">
        <button className="secondary" onClick={() => action('reports')}>گزارش نظرات</button>
        <button className="secondary" onClick={() => action('categories')}>دسته‌بندی و تخصص‌ها</button>
        <button className="secondary" onClick={() => action('workshops')}>مدیریت تعمیرگاه‌ها</button>
        <button className="secondary" onClick={() => action('admins')}>افزودن ادمین جدید</button>
      </div>}
      {modal === 'admins' && <AdminsPanel onCreated={() => setCounts(current => ({ ...current, createdAdmins: current.createdAdmins + 1 }))} />}
    </Modal>}
  </Dashboard>;
}
