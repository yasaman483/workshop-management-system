// These routes and payloads follow users-management-api, commit 1d7d605.
let accessToken = null;
let refreshRequest = null;

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.status = status;
  }
}

function errorMessage(status, body) {
  const messages = {
    401: 'شماره تلفن یا رمز عبور نادرست است؛ دوباره وارد شوید.',
    403: 'حساب شما غیرفعال است یا اجازهٔ این عملیات را ندارید.',
    409: 'این شماره تلفن قبلاً ثبت شده است.',
    429: 'تعداد تلاش‌های ناموفق زیاد است. کمی بعد دوباره تلاش کنید.',
  };
  if (messages[status]) return messages[status];
  if (status === 422) {
    const field = body?.detail?.[0]?.loc?.at(-1);
    if (field === 'phone') return 'شماره تلفن را به صورت 09123456789 وارد کنید.';
    if (field === 'password') return 'رمز باید ۸ تا ۶۴ کاراکتر، شامل حرف و عدد و حداکثر ۷۲ بایت باشد.';
    return 'اطلاعات واردشده معتبر نیست. فیلدهای فرم را بررسی کنید.';
  }
  return 'ارتباط با سرویس حساب کاربری برقرار نشد. دوباره تلاش کنید.';
}

async function request(path, { method = 'GET', body, authenticated = false, retry = true } = {}) {
  let response;
  try {
    response = await fetch(path, {
      method,
      credentials: 'include',
      headers: {
        Accept: 'application/json',
        ...(body ? { 'Content-Type': 'application/json' } : {}),
        ...(authenticated && accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
      },
      ...(body ? { body: JSON.stringify(body) } : {}),
    });
  } catch {
    throw new ApiError(errorMessage(0));
  }
  if (response.status === 401 && authenticated && retry) {
    await api.refresh();
    return request(path, { method, body, authenticated, retry: false });
  }
  if (response.status === 204) return null;
  let data;
  try { data = await response.json(); } catch { throw new ApiError(errorMessage(response.status), response.status); }
  if (!response.ok) throw new ApiError(errorMessage(response.status, data), response.status);
  return data;
}

export function normalizePhone(value) {
  return value.trim().replace(/[۰-۹٠-٩]/g, digit => String(digit.charCodeAt(0) - (digit >= '۰' ? 1776 : 1632)));
}

export const rolePath = role => ({ CUSTOMER: '/customer', SHOP_MANAGER: '/manager', ADMIN: '/admin' })[role];

export const api = {
  register: data => request('/auth/register', { method: 'POST', body: data }),
  async login(phone, password) {
    const data = await request('/auth/login', { method: 'POST', body: { phone, password } });
    accessToken = data.access_token;
    return api.me();
  },
  me: () => request('/auth/me', { authenticated: true }),
  refresh() {
    if (!refreshRequest) {
      refreshRequest = request('/auth/refresh', { method: 'POST' })
        .then(data => { accessToken = data.access_token; })
        .catch(error => { accessToken = null; throw error; })
        .finally(() => { refreshRequest = null; });
    }
    return refreshRequest;
  },
  async logout() {
    await request('/auth/logout', { method: 'POST' });
    accessToken = null;
  },
};
