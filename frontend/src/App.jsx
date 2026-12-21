import { useEffect, useState } from 'react';
import Auth, { Recovery } from './Auth.jsx';
import Customer from './Customer.jsx';
import Manager from './Manager.jsx';
import Admin from './Admin.jsx';
import Landing from './Landing.tsx';
import { rolePath } from './api.js';
import { SessionProvider, useSession } from './session.jsx';

function Pages() {
  const { user, loading, error, restore } = useSession();
  const [path, setPath] = useState(window.location.pathname.replace(/\/$/, '') || '/');
  useEffect(() => {
    const onPopState = () => setPath(window.location.pathname.replace(/\/$/, '') || '/');
    window.addEventListener('popstate', onPopState);
    return () => window.removeEventListener('popstate', onPopState);
  }, []);
  useEffect(() => {
    if (path === '/guest') {
      window.history.replaceState(window.history.state, '', '/' + window.location.search + window.location.hash);
      setPath('/');
      return;
    }
    const titles = { '/': 'نوبت‌دهی تعمیرگاه خودرو', '/login': 'ورود', '/recover': 'بازیابی رمز عبور', '/signup': 'ثبت‌نام', '/customer': 'خانه', '/manager': 'تعمیرگاه من', '/admin': 'مدیریت' };
    document.title = `مکامن | ${titles[path] || 'صفحه پیدا نشد'}`;
    window.scrollTo(0, 0);
  }, [path]);

  function navigate(next) {
    window.history.pushState({}, '', next);
    setPath(next);
  }

  const protectedPage = ['/customer', '/manager', '/admin'].includes(path);
  useEffect(() => {
    if (!protectedPage || loading || error) return;
    const destination = user ? rolePath(user.role) : '/login';
    if (path !== destination) {
      window.history.replaceState({}, '', destination);
      setPath(destination);
    }
  }, [path, protectedPage, user, loading, error]);

  if (protectedPage && loading) return <main className="phone not-found"><p role="status">در حال بررسی حساب کاربری…</p></main>;
  if (protectedPage && error) return <main className="phone not-found"><p className="error" role="alert">{error}</p><button className="primary" onClick={restore}>تلاش دوباره</button><p><a href="/login">بازگشت به ورود</a></p></main>;
  if (protectedPage && (!user || rolePath(user.role) !== path)) return null;

  if (path === '/recover') return <Recovery navigate={navigate} />;
  if (path === '/' || path === '/guest') return <Landing navigate={navigate} />;
  if (['/login', '/signup'].includes(path)) return <Auth key={path} signup={path === '/signup'} navigate={navigate} />;
  if (path === '/customer') return <Customer />;
  if (path === '/manager') return <Manager />;
  if (path === '/admin') return <Admin />;
  return <main className="phone not-found"><h1 className="brand">صفحه پیدا نشد</h1><p>آدرس صفحه را بررسی کنید.</p><a className="primary" href="/login">بازگشت به ورود</a></main>;
}

export default function App() {
  return <SessionProvider><Pages /></SessionProvider>;
}
