import { useState } from 'react';
import { Icon } from './components.jsx';
import { PasswordInput } from './Auth.jsx';
import { normalizePhone } from './api.js';
import { useSession } from './session.jsx';

export function NameFields({ user }) {
  return <div className="account-names">
    <label>نام<input name="first_name" defaultValue={user.first_name} autoComplete="given-name" maxLength={60} required /></label>
    <label>نام خانوادگی<input name="last_name" defaultValue={user.last_name} autoComplete="family-name" maxLength={60} required /></label>
  </div>;
}

export function AccountPanel() {
  const { user, logout, updateProfile } = useSession();
  const [editing, setEditing] = useState(false);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);

  async function submit(event) {
    event.preventDefault();
    if (pending) return;
    const data = Object.fromEntries(new FormData(event.currentTarget));
    const changes = {};
    for (const key of ['first_name', 'last_name', 'phone']) {
      const value = key === 'phone' ? normalizePhone(data[key]) : data[key].trim();
      if (value !== user[key]) changes[key] = value;
    }
    if (changes.phone !== undefined && !/^09\d{9}$/.test(changes.phone)) return setError('شمارهٔ همراه را با ۰۹ و در ۱۱ رقم وارد کنید.');
    if (data.new_password !== data.confirm) return setError('رمز جدید و تکرار آن یکسان نیستند.');
    if (data.new_password) changes.new_password = data.new_password;
    if (!Object.keys(changes).length) return setError('هنوز تغییری وارد نکرده‌اید.');
    if (changes.phone || changes.new_password) {
      if (!data.current_password) return setError('برای تغییر شماره یا رمز، رمز فعلی را وارد کنید.');
      changes.current_password = data.current_password;
    }
    setPending(true);
    setError('');
    try {
      await updateProfile(changes);
      setEditing(false);
      setSaved(true);
    } catch (failure) { setError(failure.message); }
    finally { setPending(false); }
  }

  if (editing) return <form className="form-stack account-form" onSubmit={submit}>
    <NameFields user={user} />
    <label>شماره تلفن همراه<input name="phone" type="tel" dir="ltr" autoComplete="tel" defaultValue={user.phone} maxLength={11} required /></label>
    <small className="muted">برای تغییر شماره یا رمز عبور، رمز فعلی را وارد کنید. رمز جدید باید ۸ تا ۶۴ کاراکتر و شامل حرف و عدد باشد.</small>
    <PasswordInput current name="current_password" label="رمز عبور فعلی" required={false} />
    <PasswordInput name="new_password" label="رمز عبور جدید" required={false} />
    <PasswordInput name="confirm" label="تکرار رمز عبور جدید" required={false} />
    {error && <p className="error" role="alert">{error}</p>}
    <button className="primary" disabled={pending}>{pending ? 'در حال ذخیره…' : 'ذخیرهٔ تغییرات'}</button>
    <button className="secondary" type="button" disabled={pending} onClick={() => { setEditing(false); setError(''); }}>انصراف</button>
  </form>;

  return <>
    <div className="profile-details">
      <span className="icon-circle"><Icon name="user" /></span>
      <p>{user.first_name} {user.last_name}</p><p className="muted"><bdi>{user.phone}</bdi></p>
      <p className="muted">{{ CUSTOMER: 'مالک خودرو', SHOP_MANAGER: 'مدیر تعمیرگاه', ADMIN: 'مدیر سامانه' }[user.role]}</p>
    </div>
    {saved && <p className="success" role="status">اطلاعات حساب به‌روز شد.</p>}
    {error && <p className="error" role="alert">{error}</p>}
    <div className="form-stack">
      <button className="secondary" disabled={pending} onClick={() => { setEditing(true); setSaved(false); setError(''); }}>ویرایش حساب کاربری</button>
      <button className="primary" disabled={pending} onClick={async () => {
        setPending(true);
        try { await logout(); } catch (failure) { setError(failure.message); setPending(false); }
      }}><Icon name="logout" />{pending ? 'در حال خروج…' : 'خروج از حساب'}</button>
    </div>
  </>;
}
