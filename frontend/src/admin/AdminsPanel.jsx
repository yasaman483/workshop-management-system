import { useState } from 'react';
import { api } from '../api.js';
import { ErrorLine } from './PanelStatus.jsx';

export default function AdminsPanel({ onCreated }) {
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
