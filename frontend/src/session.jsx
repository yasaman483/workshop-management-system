import { createContext, useContext, useEffect, useState } from 'react';
import { api, rolePath } from './api.js';

const SessionContext = createContext(null);

export function SessionProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  async function restore() {
    setLoading(true);
    setError('');
    try {
      await api.refresh();
      const profile = await api.me();
      if (!rolePath(profile.role)) throw new Error('نقش حساب کاربری شناخته‌شده نیست.');
      setUser(profile);
    } catch (failure) {
      setUser(null);
      if (![401, 403].includes(failure.status)) setError(failure.message);
    } finally { setLoading(false); }
  }

  useEffect(() => { restore(); }, []);

  async function login(phone, password, selectedRole) {
    const profile = await api.login(phone, password);
    if (selectedRole && profile.role !== 'ADMIN' && selectedRole !== profile.role) {
      await logout();
      throw new Error('نوع حساب انتخاب‌شده با این شماره مطابقت ندارد. گزینهٔ دیگر را انتخاب کنید.');
    }
    if (!rolePath(profile.role)) throw new Error('نقش حساب کاربری شناخته‌شده نیست.');
    setError('');
    setUser(profile);
    return profile;
  }

  async function recover(body) {
    const profile = await api.completeRecovery(body);
    setUser(profile);
    setError('');
    return profile;
  }

  async function logout() {
    await api.logout();
    setUser(null);
  }

  return <SessionContext.Provider value={{ user, loading, error, restore, login, logout, recover }}>{children}</SessionContext.Provider>;
}

export const useSession = () => useContext(SessionContext);
