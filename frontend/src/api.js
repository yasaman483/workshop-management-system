let accessToken = null;
let refreshRequest = null;

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.status = status;
  }
}

function errorMessage(status, body, path = '') {
  const detail = typeof body?.detail === 'string' ? body.detail : '';
  if (path.startsWith('/auth/recovery')) {
    if (status === 503) return 'ارسال پیامک بازیابی در حال حاضر فعال نیست.';
    if (status === 400) return 'کد یا مهلت بازیابی معتبر نیست. دوباره درخواست کد بدهید.';
    if (detail === 'Choose a different password') return 'رمز جدید باید با رمز قبلی متفاوت باشد.';
  }
  if (path === '/auth/me') {
    if (detail === 'Current password required') return 'رمز فعلی درست نیست.';
    if (detail.includes('Fixed administrator')) return 'شمارهٔ مدیر پیش‌فرض قابل تغییر نیست.';
    if (status === 401) return 'دوباره وارد حساب شوید.';
  }
  if (path.endsWith('/customer-reviews')) return status === 404
    ? 'نظرات مالک خودرو فقط برای نوبت فعال در دسترس است.' : 'دریافت نظرات مالک خودرو انجام نشد. دوباره تلاش کنید.';
  if (path.startsWith('/workshops') && !path.includes('/reviews') && !path.endsWith('/rating')) {
    if (detail === 'Capacity below booking count') return 'ظرفیت نمی‌تواند کمتر از تعداد رزروهای فعلی باشد.';
    if (detail === 'Holiday controls this slot') return 'این بازه به دلیل تعطیلی مسدود است.';
    if (detail === 'Appointment already finalized') return 'وضعیت نوبت قبلاً نهایی شده است.';
    if (detail === 'Appointment has not started') return 'پس از شروع نوبت می‌توانید مراجعه یا عدم مراجعه را ثبت کنید.';
    if (status === 413) return 'حجم یا ابعاد تصویر بیش از حد مجاز است.';
    if (status === 415) return 'فرمت تصویر پشتیبانی نمی‌شود.';
    if (status === 403) return 'اجازهٔ انجام این عملیات را ندارید.';
    if (detail) return detail;
    return 'دریافت یا ذخیرهٔ اطلاعات تعمیرگاه انجام نشد. دوباره تلاش کنید.';
  }
  if (path.startsWith('/admin')) {
    const detail = String(body?.detail || '');
    if (status === 409) {
      if (detail.includes('Report already resolved')) return 'این گزارش قبلاً بررسی شده است. فهرست را به‌روز کنید.';
      if (detail.includes('Phone number is already registered')) return 'این شماره تلفن قبلاً ثبت شده است.';
      if (detail.includes('own account')) return 'نمی‌توانید حساب خودتان را غیرفعال کنید.';
      if (detail.includes('built-in admin')) return 'حساب مدیر پیش‌فرض سامانه قابل غیرفعال‌سازی نیست.';
      if (detail.includes('Specialty is used')) return 'این تخصص در یک یا چند تعمیرگاه استفاده می‌شود؛ به‌جای حذف آن را غیرفعال کنید.';
      if (detail.includes('specialty with this name')) return 'تخصصی با این نام از قبل وجود دارد.';
      if (detail.includes('does not belong')) return 'این مورد متعلق به همین بخش نیست.';
      if (detail.includes('brand with this name')) return 'برندی با این نام از قبل وجود دارد.';
      if (detail.includes('has a model with this name')) return 'این برند قبلاً مدلی با این نام دارد.';
      if (detail.includes('has models')) return 'این برند مدل دارد؛ ابتدا مدل‌های آن را حذف کنید.';
      if (detail.includes('used by one or more vehicles')) return 'این مدل در یک یا چند خودرو استفاده شده و قابل حذف نیست.';
      return 'این عملیات با وضعیت فعلی سامانه سازگار نیست.';
    }
    if (status === 404) return 'کاربر، تعمیرگاه یا مورد درخواستی پیدا نشد.';
    if (status === 403) {
      if (detail.includes('inactive')) return 'حساب شما غیرفعال شده است.';
      return 'دسترسی به بخش مدیریت برای این حساب مجاز نیست.';
    }
    if (status === 401) return 'نشست شما منقضی شده است. دوباره وارد شوید.';
    if (status === 422) {
      const field = body?.detail?.[0]?.loc?.at(-1);
      if (field === 'phone') return 'شماره تلفن را به صورت 09123456789 وارد کنید.';
      if (field === 'password') return 'رمز عبور باید ۸ تا ۶۴ کاراکتر، شامل حرف و عدد باشد.';
      if (field === 'name') return 'نام وارد شده معتبر نیست.';
      if (field === 'vehicle_type') return 'نوع خودرو را انتخاب کنید.';
      if (field === 'reason') return 'دلیل غیرفعال‌سازی را وارد کنید.';
      return 'اطلاعات واردشده معتبر نیست.';
    }
    return 'عملیات مدیریت انجام نشد. دوباره تلاش کنید.';
  }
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
  if (path.startsWith('/notifications')) {
    const detail = String(body?.detail || '');
    if (status === 401) return 'برای مشاهدهٔ اعلان‌ها باید وارد حساب شوید.';
    if (status === 403) return 'دسترسی به این اعلان مجاز نیست.';
    if (status === 404) {
      if (detail.includes('Notification not found')) return 'این اعلان پیدا نشد یا به حساب شما تعلق ندارد.';
      return 'اعلان درخواستی پیدا نشد.';
    }
    if (status === 422) return 'درخواست اعلان‌ها معتبر نیست؛ صفحه را دوباره باز کنید.';
    return 'دریافت اعلان‌ها انجام نشد. دوباره تلاش کنید.';
  }
  if (path.startsWith('/reviews') || path.endsWith('/rating') || path.includes('/reviews')) {
    const detail = String(body?.detail || '');
    if (status === 401) return 'برای ثبت یا مشاهدهٔ نظر باید وارد حساب شوید.';
    if (status === 403) {
      if (detail.includes('not allowed')) return 'اجازهٔ ثبت نظر برای این نوبت را ندارید.';
      return 'اجازهٔ ثبت یا گزارش این نظر را ندارید.';
    }
    if (status === 404) {
      if (detail.includes('Review not found')) return 'این نظر پیدا نشد؛ ممکن است حذف شده باشد.';
      return 'تعمیرگاه یا نظر درخواستی پیدا نشد.';
    }
    if (status === 409) {
      if (detail.includes('not attended') || detail.includes('does not exist or is not attended')) return 'فقط برای نوبت‌های انجام‌شده می‌توانید نظر ثبت کنید.';
      if (detail.includes('already reviewed')) return 'قبلاً برای این نوبت نظر ثبت کرده‌اید.';
      if (detail.includes('already reported')) return 'قبلاً این نظر را گزارش کرده‌اید.';
      return 'این عملیات با وضعیت فعلی نظر سازگار نیست.';
    }
    if (status === 422) {
      const field = body?.detail?.[0]?.loc?.at(-1);
      if (field === 'rating') return 'امتیاز باید عددی بین ۱ تا ۵ باشد.';
      if (field === 'comment') return 'متن نظر بیش از حد مجاز طولانی است.';
      if (field === 'reason') return 'دلیل گزارش را وارد کنید.';
      return 'اطلاعات نظر معتبر نیست.';
    }
    return 'ثبت یا دریافت نظر انجام نشد. دوباره تلاش کنید.';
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
    if (['password', 'new_password'].includes(field)) return 'رمز باید ۸ تا ۶۴ کاراکتر، شامل حرف و عدد و حداکثر ۷۲ بایت باشد.';
    return 'اطلاعات واردشده معتبر نیست. فیلدهای فرم را بررسی کنید.';
  }
  return 'ارتباط با سرویس حساب کاربری برقرار نشد. دوباره تلاش کنید.';
}

/**
 * @template [T=any]
 * @param {string} path
 * @param {{method?: string, body?: unknown, form?: FormData, authenticated?: boolean, retry?: boolean}} [options]
 * @returns {Promise<T>}
 */
export async function request(path, { method = 'GET', body, form, authenticated = false, retry = true } = {}) {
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
      body: form ?? (body ? JSON.stringify(body) : undefined),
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
    return request(path, { method, body, form, authenticated, retry: false });
  }
  if (response.status === 204) return null;
  let data;
  try { data = await response.json(); } catch { throw new ApiError(errorMessage(response.status, null, path), response.status); }
  if (!response.ok) throw new ApiError(errorMessage(response.status, data, path), response.status);
  return data;
}

export const normalizeDigits = value => value.replace(/[۰-۹٠-٩]/g, digit => String(digit.charCodeAt(0) - (digit >= '۰' ? 1776 : 1632)));
export const normalizePhone = value => normalizeDigits(value.trim()).replace(/^\+98/, '0');

export const rolePath = role => ({ CUSTOMER: '/customer', SHOP_MANAGER: '/manager', ADMIN: '/admin' })[role];

export const api = {
  get accessToken() { return accessToken; },
  editProfile: body => request('/auth/me', { method: 'PATCH', body, authenticated: true }),
  requestRecovery: phone => request('/auth/recovery/request', { method: 'POST', body: { phone } }),
  verifyRecovery: (phone, code) => request('/auth/recovery/verify', { method: 'POST', body: { phone, code } }),
  async completeRecovery(body) {
    const data = await request('/auth/recovery/complete', { method: 'POST', body });
    accessToken = data.access_token;
    return api.me();
  },
  adminEditUser: (id, body) => request(`/admin/users/${id}`, { method: 'PATCH', body, authenticated: true }),
  adminReports: (state, offset) => request(`/admin/review-reports?state=${state}&offset=${offset}&limit=21`, { authenticated: true }),
  resolveReport: (id, body) => request(`/admin/review-reports/${id}`, { method: 'PATCH', body, authenticated: true }),
  workingHours: id => request(`/workshops/${id}/working-hours`),
  suggestions: params => request(`/workshops/suggestions?${params}`),
  datedSlots: (id, date) => request(`/workshops/${id}/slots?slot_date=${date}`, { authenticated: true }),
  editSlot: (id, slot, body) => request(`/workshops/${id}/slots/${slot}`, { method: 'PATCH', body, authenticated: true }),
  changeAppointment: (id, booking, body) => request(`/workshops/${id}/appointments/${booking}`, { method: 'PATCH', body, authenticated: true }),
  customerReviews: id => request(`/appointments/${id}/customer-reviews`, { authenticated: true }),
  listVehicles: () => request('/vehicles', { authenticated: true }),
  createVehicle: body => request('/vehicles', { method: 'POST', body, authenticated: true }),
  updateVehicle: (id, body) => request(`/vehicles/${id}`, { method: 'PATCH', body, authenticated: true }),
  deleteVehicle: id => request(`/vehicles/${id}`, { method: 'DELETE', authenticated: true }),
  vehicleBrands: () => request('/vehicle-brands', { authenticated: true }),
  vehicleModels: brandId => request(`/vehicle-brands/${brandId}/models`, { authenticated: true }),
  vehicleAppointmentHistory: vehicleId => request(`/vehicles/${vehicleId}/appointment-history`, { authenticated: true }),
  listWorkshops: (filters = {}) => {
    const params = new URLSearchParams({ limit: String(filters.limit ?? 100), offset: String(filters.offset ?? 0) });
    if (filters.q?.trim()) params.set('q', filters.q.trim());
    if (filters.cityId) params.set('city_id', filters.cityId);
    if (filters.specialtyId) params.set('specialty_id', filters.specialtyId);
    return request(`/workshops?${params}`);
  },
  listWorkshopCities: () => request('/workshops/cities'),
  listWorkshopSpecialties: () => request('/workshops/specialties'),
  workshopAvailability: (workshopId, fromDate, toDate = fromDate) => request(`/workshops/${workshopId}/availability?from_date=${encodeURIComponent(fromDate)}&to_date=${encodeURIComponent(toDate)}`),
  workshopAppointments: (id, status = 'BOOKED', offset = 0) => {
    const params = new URLSearchParams({ status, offset: String(offset), limit: '21' });
    return request(`/workshops/${id}/appointments?${params}`, { authenticated: true });
  },
  listAppointments: () => request('/appointments', { authenticated: true }),
  adminMe: () => request('/admin/me', { authenticated: true }),
  createAdmin: body => request('/admin/admins', { method: 'POST', body, authenticated: true }),
  adminUsers: (filters = {}) => {
    const params = new URLSearchParams({ page: '1', page_size: '100' });
    if (filters.role) params.set('role', filters.role);
    if (typeof filters.isActive === 'boolean') params.set('is_active', String(filters.isActive));
    if (filters.search?.trim()) params.set('search', filters.search.trim());
    return request(`/admin/users?${params}`, { authenticated: true });
  },
  adminUser: id => request(`/admin/users/${id}`, { authenticated: true }),
  adminActivateUser: id => request(`/admin/users/${id}/activate`, { method: 'POST', authenticated: true }),
  adminDeactivateUser: id => request(`/admin/users/${id}/deactivate`, { method: 'POST', authenticated: true }),
  adminActivateWorkshop: id => request(`/admin/workshops/${id}/activate`, { method: 'POST', authenticated: true }),
  adminDeactivateWorkshop: (id, reason) => request(`/admin/workshops/${id}/deactivate`, { method: 'POST', body: { reason }, authenticated: true }),
  adminSpecialties: (filters = {}) => {
    const params = new URLSearchParams();
    if (typeof filters.isActive === 'boolean') params.set('is_active', String(filters.isActive));
    const suffix = params.toString();
    return request(`/admin/specialties${suffix ? `?${suffix}` : ''}`, { authenticated: true });
  },
  adminCreateSpecialty: name => request('/admin/specialties', { method: 'POST', body: { name }, authenticated: true }),
  adminUpdateSpecialty: (id, body) => request(`/admin/specialties/${id}`, { method: 'PATCH', body, authenticated: true }),
  adminDeleteSpecialty: id => request(`/admin/specialties/${id}`, { method: 'DELETE', authenticated: true }),
  adminCreateBrand: name => request('/admin/vehicle-brands', { method: 'POST', body: { name }, authenticated: true }),
  adminDeleteBrand: id => request(`/admin/vehicle-brands/${id}`, { method: 'DELETE', authenticated: true }),
  adminCreateModel: (brandId, body) => request(`/admin/vehicle-brands/${brandId}/models`, { method: 'POST', body, authenticated: true }),
  adminDeleteModel: id => request(`/admin/vehicle-models/${id}`, { method: 'DELETE', authenticated: true }),
  listBrands: () => request('/vehicle-brands', { authenticated: true }),
  listModels: brandId => request(`/vehicle-brands/${brandId}/models`, { authenticated: true }),
  createAppointment: body => request('/appointments', { method: 'POST', body, authenticated: true }),
  cancelAppointment: (appointmentId, cancelReason = null) => request(`/appointments/${appointmentId}/cancel`, { method: 'POST', body: { cancel_reason: cancelReason }, authenticated: true }),
  rescheduleAppointment: (appointmentId, newSlotId) => request(`/appointments/${appointmentId}/reschedule`, { method: 'POST', body: { new_slot_id: newSlotId }, authenticated: true }),

  createReview: body => request('/reviews', { method: 'POST', body, authenticated: true }),
  workshopReviews: workshopId => request(`/workshops/${workshopId}/reviews`),
  workshopRating: workshopId => request(`/workshops/${workshopId}/rating`),
  reportReview: (reviewId, reason) => request(`/reviews/${reviewId}/reports`, { method: 'POST', body: { reason }, authenticated: true }),

  notifications: (filters = {}) => {
    const params = new URLSearchParams({ limit: String(filters.limit ?? 20) });
    if (filters.beforeId) params.set('before_id', String(filters.beforeId));
    return request(`/notifications?${params}`, { authenticated: true });
  },
  unreadNotificationCount: () => request('/notifications/unread-count', { authenticated: true }),
  markNotificationRead: id => request(`/notifications/${id}/read`, { method: 'PATCH', authenticated: true }),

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
