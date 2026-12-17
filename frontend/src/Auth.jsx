import { useState } from 'react';
import { Brand, Modal } from './components.jsx';
import { api, normalizePhone, rolePath } from './api.js';
import { useSession } from './session.jsx';
import './auth.css';

function Promo({ compact }) {
  return <aside className={`promo ${compact ? 'compact' : ''}`} aria-label="خدمات مکامن">
    <div className="promo-photo"><span className="dot-pattern" aria-hidden="true" /><img src="/images/mechanic.png" alt="تعمیرکار در حال سرویس موتور خودرو" /></div>
    <div className="promo-copy"><h2>خودروی شما، شایسته بهترین مراقبت‌هاست</h2><p>با خدمات تخصصی و سرویس‌های باکیفیت،<br />آسودگی خاطر و اطمینان را در هر مسیر تجربه کنید.</p></div>
  </aside>;
}

function PasswordVisibilityButton({ visible, onToggle }) {
  return <button type="button" className="password-toggle" aria-label={visible ? 'پنهان‌کردن رمز عبور' : 'نمایش رمز عبور'} aria-pressed={visible} onClick={onToggle}>
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
      <path d="M2 12s3.7-7 10-7 10 7 10 7-3.7 7-10 7S2 12 2 12Z" />
      <circle cx="12" cy="12" r="3" />
      {visible && <path d="m4 4 16 16" />}
    </svg>
  </button>;
}

export function RoleChoice({ signup }) {
  return <div className="role-choice" role="radiogroup" aria-label="نوع حساب">
    {[['CUSTOMER', 'مالک خودرو'], ['SHOP_MANAGER', 'مدیر تعمیرگاه']].map(([role, label]) =>
      <label key={role}><input type="radio" name="role" value={role} defaultChecked={signup && role === 'CUSTOMER'} required={signup} /><span>{label}</span></label>
    )}
  </div>;
}

export default function Auth({ signup, navigate }) {
  const { login, loading } = useSession();
  const [error, setError] = useState('');
  const [pending, setPending] = useState(false);
  const [registered, setRegistered] = useState(false);
  const [modal, setModal] = useState(null);
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [remembered] = useState(() => { try { const phone = localStorage.getItem('makamen.remembered') || ''; return /^09\d{9}$/.test(phone) ? phone : ''; } catch { return ''; } });

  async function submit(event) {
    event.preventDefault();
    if (pending || loading || registered) return;
    const form = event.currentTarget;
    setError('');
    const data = Object.fromEntries(new FormData(form));
    const phone = normalizePhone(data.phone);
    if (!/^09\d{9}$/.test(phone)) {
      setError('شماره تلفن را به صورت 09123456789 وارد کنید.');
      return;
    }
    if (signup && data.password !== data.confirmPassword) {
      setError('رمز عبور و تکرار آن یکسان نیستند.');
      return;
    }
    if (signup && (!data.firstName.trim() || !data.lastName.trim())) {
      setError('نام و نام خانوادگی را وارد کنید.');
      return;
    }
    if (signup && (!/\p{L}/u.test(data.password) || !/\p{Nd}/u.test(data.password) || new TextEncoder().encode(data.password).length > 72)) {
      setError('رمز باید شامل حرف و عدد و حداکثر ۷۲ بایت باشد.');
      return;
    }
    setPending(true);
    let accountCreated = false;
    try {
      if (signup) {
        await api.register({ first_name: data.firstName.trim(), last_name: data.lastName.trim(), phone, password: data.password, role: data.role });
        accountCreated = true;
      }
      const profile = await login(phone, data.password, data.role);
      try {
        if (data.remember) localStorage.setItem('makamen.remembered', phone);
        else localStorage.removeItem('makamen.remembered');
      } catch { /* Remembering a phone is optional. */ }
      navigate(rolePath(profile.role));
    } catch (failure) {
      if (accountCreated) { setRegistered(true); form.reset(); }
      setError(failure.message);
    } finally { setPending(false); }
  }

  return <main className={`phone auth ${signup ? 'signup' : 'login'}`}>
    <header className="auth-heading"><h1 className="brand"><Brand /></h1><p>راه‌حلی مطمئن برای خودروی شما</p><small>{signup ? 'برای استفاده از خدمات، اطلاعات زیر را وارد کنید' : 'برای ادامه وارد حساب کاربری خود شوید'}</small></header>
    <form className="auth-form" onSubmit={submit}>
      {signup && <div className="name-fields"><input name="firstName" aria-label="نام" placeholder="نام" autoComplete="given-name" required maxLength={60} /><input name="lastName" aria-label="نام خانوادگی" placeholder="نام خانوادگی" autoComplete="family-name" required maxLength={60} /></div>}
      <input name="phone" type="tel" inputMode="tel" aria-label="شماره تلفن" placeholder="شماره تلفن" autoComplete={signup ? 'tel' : 'username'} defaultValue={signup ? '' : remembered} required maxLength={11} />
      <RoleChoice signup={signup} />
      <div className="password-field">
        <input name="password" type={showPassword ? 'text' : 'password'} aria-label="رمز عبور" placeholder="رمز عبور" autoComplete={signup ? 'new-password' : 'current-password'} required minLength={signup ? 8 : 1} maxLength={64} />
        <PasswordVisibilityButton visible={showPassword} onToggle={() => setShowPassword((value) => !value)} />
      </div>
      {signup && <div className="password-field">
        <input name="confirmPassword" type={showConfirmPassword ? 'text' : 'password'} aria-label="تکرار رمز عبور" placeholder="تکرار رمز عبور" autoComplete="new-password" required minLength={8} maxLength={64} />
        <PasswordVisibilityButton visible={showConfirmPassword} onToggle={() => setShowConfirmPassword((value) => !value)} />
      </div>}
      <div className="auth-options">
        <label><input type="checkbox" name={signup ? 'terms' : 'remember'} required={signup} defaultChecked={!signup && Boolean(remembered)} /><span>{signup ? <>با <button type="button" className="text-button" onClick={() => setModal('terms')}>قوانین و شرایط استفاده مکامن</button> موافقم.</> : 'مرا به خاطر بسپار'}</span></label>
        {!signup && <button type="button" className="text-button" onClick={() => setModal('reset')}>رمز عبور خود را فراموش کرده‌اید؟</button>}
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {registered && <p className="success" role="status">حساب شما ایجاد شد؛ برای ادامه از صفحهٔ ورود اقدام کنید.</p>}
      <button type="submit" className="primary auth-submit" disabled={pending || loading || registered}>{pending ? 'در حال ارسال…' : signup ? 'ایجاد حساب کاربری' : 'ورود'}</button>
      <p className="auth-switch">{signup ? 'حساب کاربری دارید؟ ' : 'حساب کاربری ندارید؟'}<a href={signup ? '/login' : '/signup'} onClick={event => { event.preventDefault(); navigate(signup ? '/login' : '/signup'); }}>{signup ? 'وارد شوید' : 'ثبت‌نام کنید'}</a></p>
    </form>
    <Promo compact={signup} />
    {modal && <Modal title={modal === 'terms' ? 'قوانین و شرایط استفاده' : 'بازیابی رمز عبور'} onClose={() => setModal(null)}><p className="modal-copy">{modal === 'terms' ? 'از اطلاعات شخصی خود و دیگران محافظت کنید. ثبت نوبت و ارائه خدمات باید با هماهنگی تعمیرگاه انجام شود.' : 'بازیابی رمز عبور هنوز در این نسخه در دسترس نیست.'}</p><button className="primary" onClick={() => setModal(null)}>متوجه شدم</button></Modal>}
  </main>;
}
