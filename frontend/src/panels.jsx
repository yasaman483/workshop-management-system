import { Icon } from './components.jsx';
import { useState } from 'react';
import { useSession } from './session.jsx';

export function AccountPanel() {
  const { user, logout } = useSession();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  return <><div className="profile-details"><span className="icon-circle"><Icon name="user" /></span><p>{user.first_name} {user.last_name}</p><p className="muted">{user.phone}</p><p className="muted">{{ CUSTOMER: 'مشتری', SHOP_MANAGER: 'مدیر تعمیرگاه', ADMIN: 'مدیر سامانه' }[user.role]}</p></div>{error && <p className="error" role="alert">{error}</p>}<button className="primary" disabled={pending} onClick={async () => { setPending(true); setError(''); try { await logout(); } catch (failure) { setError(failure.message); setPending(false); } }}><Icon name="logout" />{pending ? 'در حال خروج…' : 'خروج از حساب'}</button></>;
}
