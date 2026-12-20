import { useState, useEffect } from 'react';
import { Empty, SectionTitle } from '../components.jsx';
import { api } from '../api.js';
import { faNumber } from '../utils/formatters.js';
import { ErrorLine, Loading, StatusTag } from './PanelStatus.jsx';

const vehicleTypeLabels = { CAR: 'سواری', SUV: 'شاسی‌بلند', PICKUP: 'وانت', VAN: 'ون', MOTORCYCLE: 'موتورسیکلت', TRUCK: 'کامیون' };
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

export default function CategoriesPanel() {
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
