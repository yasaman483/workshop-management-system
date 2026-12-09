// Auth: users-management-api 1d7d605. Vehicles: vehicles-development cd0eab6.
let accessToken = null;
let refreshRequest = null;

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.status = status;
  }
}

function errorMessage(status, body, path = '') {
  if (path.startsWith('/appointments')) {
    if (status === 404) return 'نوبت یا زمان انتخاب‌شده پیدا نشد. اطلاعات را دوباره دریافت کنید.';
    if (status === 409) {
      const detail = String(body?.detail || '').toLocaleLowerCase();
      if (detail.includes('vehicle already has an active appointment')) return 'این خودرو از قبل نوبت فعال دارد؛ نوبت قبلی را لغو کنید یا خودروی دیگری انتخاب کنید.';
      if (detail.includes('slot is full') || detail.includes('slot is not available')) return 'این زمان همین حالا رزرو شده است؛ زمان دیگری انتخاب کنید.';
      if (detail.includes('workshop is not available')) return 'این تعمیرگاه در حال حاضر نوبت نمی‌پذیرد.';
      return 'این زمان در دسترس نیست؛ فهرست زمان‌ها به‌روز شد، دوباره انتخاب کنید.';
    }
    if (status === 422) return 'اطلاعات رزرو معتبر نیست. خودرو و زمان انتخاب‌شده را بررسی کنید.';
    return 'عملیات نوبت انجام نشد. دوباره تلاش کنید.';
  }
  if (path.startsWith('/vehicle')) {
    if (status === 401) return 'نشست شما منقضی شده است. دوباره وارد شوید.';
    if (status === 403) return 'اجازهٔ مدیریت این خودرو را ندارید.';
    if (status === 409) return 'خودرویی با این پلاک قبلاً ثبت شده است.';
    if (status === 404) return 'خودرو یا اطلاعات انتخاب‌شده در دسترس نیست. فهرست را دوباره دریافت کنید.';
    if (status === 422) return 'مدل خودرو و بخش‌های پلاک را بررسی کنید؛ تعداد رقم‌ها باید ۲، ۳ و ۲ باشد.';
    return 'دریافت یا ذخیرهٔ اطلاعات خودرو انجام نشد. دوباره تلاش کنید.';
  }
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
    throw new ApiError(errorMessage(0, null, path));
  }
  if (response.status === 401 && authenticated && retry) {
    try { await api.refresh(); }
    catch (failure) {
      if (path.startsWith('/vehicle')) throw new ApiError(errorMessage(failure.status, null, path), failure.status);
      throw failure;
    }
    return request(path, { method, body, authenticated, retry: false });
  }
  if (response.status === 204) return null;
  let data;
  try { data = await response.json(); } catch { throw new ApiError(errorMessage(response.status, null, path), response.status); }
  if (!response.ok) throw new ApiError(errorMessage(response.status, data, path), response.status);
  return data;
}

export const normalizeDigits = value => value.replace(/[۰-۹٠-٩]/g, digit => String(digit.charCodeAt(0) - (digit >= '۰' ? 1776 : 1632)));
export const normalizePhone = value => normalizeDigits(value.trim());

export const rolePath = role => ({ CUSTOMER: '/customer', SHOP_MANAGER: '/manager', ADMIN: '/admin' })[role];

export const api = {
  listVehicles: () => request('/vehicles', { authenticated: true }),
  createVehicle: body => request('/vehicles', { method: 'POST', body, authenticated: true }),
  updateVehicle: (id, body) => request(`/vehicles/${id}`, { method: 'PATCH', body, authenticated: true }),
  deleteVehicle: id => request(`/vehicles/${id}`, { method: 'DELETE', authenticated: true }),
  vehicleBrands: () => request('/vehicle-brands', { authenticated: true }),
  vehicleModels: brandId => request(`/vehicle-brands/${brandId}/models`, { authenticated: true }),
  vehicleAppointmentHistory: vehicleId => request(`/vehicles/${vehicleId}/appointment-history`, { authenticated: true }),
  listWorkshops: (filters = {}) => {
    const params = new URLSearchParams({ limit: '100' });
    if (filters.q?.trim()) params.set('q', filters.q.trim());
    if (filters.cityId) params.set('city_id', filters.cityId);
    if (filters.specialtyId) params.set('specialty_id', filters.specialtyId);
    return request(`/workshops?${params}`);
  },
  listWorkshopCities: () => request('/workshops/cities'),
  listWorkshopSpecialties: () => request('/workshops/specialties'),
  workshopAvailability: (workshopId, fromDate, toDate = fromDate) => request(`/workshops/${workshopId}/availability?from_date=${encodeURIComponent(fromDate)}&to_date=${encodeURIComponent(toDate)}`),
  listAppointments: () => request('/appointments', { authenticated: true }),
  createAppointment: body => request('/appointments', { method: 'POST', body, authenticated: true }),
  cancelAppointment: (appointmentId, cancelReason = null) => request(`/appointments/${appointmentId}/cancel`, { method: 'POST', body: { cancel_reason: cancelReason }, authenticated: true }),
  rescheduleAppointment: (appointmentId, newSlotId) => request(`/appointments/${appointmentId}/reschedule`, { method: 'POST', body: { new_slot_id: newSlotId }, authenticated: true }),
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
