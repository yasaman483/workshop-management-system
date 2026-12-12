export type UserRole = 'CUSTOMER' | 'SHOP_MANAGER' | 'ADMIN'

export interface AuthUser {
  id: number
  first_name: string
  last_name: string
  phone: string
  role: UserRole
  is_active: boolean
}

export interface City {
  id: number
  name: string
}

export interface Specialty {
  id: number
  name: string
}

export interface WorkshopImage {
  id: number
  url: string
  is_cover: boolean
  sort_order: number
}

export interface Workshop {
  id: number
  owner: { first_name: string; last_name: string }
  name: string
  phone: string
  city_id: number
  address: string
  latitude: number
  longitude: number
  description: string | null
  change_deadline_hours: number
  is_active: boolean
  specialty_ids: number[]
  images: WorkshopImage[]
}

export interface SlotTemplate {
  id: number
  start_time: string
  end_time: string
  capacity: number
  is_active: boolean
}

export interface WorkingDay {
  weekday: number
  open_time: string
  close_time: string
  slots: SlotTemplate[]
}

export interface SlotTemplateInput {
  start_time: string
  end_time: string
  capacity: number
}

export interface ScheduleDayInput {
  weekday: number
  open_time: string
  close_time: string
  slots: SlotTemplateInput[]
}

export interface Holiday {
  id: number
  holiday_date: string
  reason: string | null
}

export interface AvailabilitySlot {
  slot_id: number
  slot_date: string
  start_time: string
  end_time: string
  availability: 'OPEN' | 'FULL'
}

export type AppointmentState = 'BOOKED' | 'ATTENDED' | 'CANCELLED' | 'NO_SHOW'

export interface ManagerAppointment {
  id: number
  status: AppointmentState
  slot_id: number
  slot_date: string
  start_time: string
  end_time: string
  customer: { first_name: string; last_name: string; phone: string }
  vehicle: { brand: string; model: string; plate_number: string }
  customer_note: string | null
  shop_note: string | null
  created_at: string
  cancelled_at: string | null
  cancel_reason: string | null
}

export interface Review {
  id: number
  appointment_id: number
  reviewer_id: number
  target_type: 'SHOP' | 'CUSTOMER'
  rating: number
  comment: string | null
  is_hidden: boolean
  created_at: string
  updated_at: string
}

export interface WorkshopRating {
  average_rating: number
  review_count: number
}

export class ApiError extends Error {
  status: number

  constructor(message: string, status = 0) {
    super(message)
    this.status = status
  }
}

let accessToken: string | null = null
let refreshRequest: Promise<void> | null = null

export function normalizePhone(value: string): string {
  return value
    .trim()
    .replace(/[۰-۹٠-٩]/g, (digit) => String(digit.charCodeAt(0) - (digit >= '۰' ? 1776 : 1632)))
    .replace(/^\+98/, '0')
}

export function rolePath(role: UserRole): string {
  return { CUSTOMER: '/customer', SHOP_MANAGER: '/manager', ADMIN: '/admin' }[role]
}

function errorMessage(status: number, body?: unknown): string {
  const detail = (body as { detail?: unknown })?.detail
  if (typeof detail === 'string') return detail
  const messages: Record<number, string> = {
    400: 'اطلاعات ارسالشده معتبر نیست.',
    401: 'برای این عملیات باید وارد شوید.',
    403: 'اجازهٔ انجام این عملیات را ندارید.',
    404: 'تعمیرگاه یا مورد درخواستی پیدا نشد.',
    409: 'این عملیات با وضعیت فعلی تداخل دارد.',
    413: 'حجم یا ابعاد تصویر بیش از حد مجاز است.',
    415: 'فرمت تصویر پشتیبانی نمیشود.',
    422: 'اطلاعات فرم را بررسی کنید.',
    429: 'تعداد تلاشها زیاد است؛ کمی بعد دوباره تلاش کنید.',
    503: 'سرویس موقتاً در دسترس نیست. مختصات را دستی روی نقشه انتخاب کنید.',
  }
  return messages[status] ?? 'ارتباط با سرور برقرار نشد.'
}

interface RequestOptions {
  method?: string
  body?: unknown
  form?: FormData
  authenticated?: boolean
  retry?: boolean
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, form, authenticated = false, retry = true } = options
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (body) headers['Content-Type'] = 'application/json'
  if (authenticated && accessToken) headers.Authorization = `Bearer ${accessToken}`

  let response: Response
  try {
    response = await fetch(path, {
      method,
      credentials: 'include',
      headers,
      body: form ?? (body ? JSON.stringify(body) : undefined),
    })
  } catch {
    throw new ApiError(errorMessage(0))
  }

  if (response.status === 401 && authenticated && retry) {
    await api.refresh()
    return request<T>(path, { ...options, retry: false })
  }
  if (response.status === 204) return undefined as T

  const contentType = response.headers.get('content-type') ?? ''
  let data: unknown
  if (contentType.includes('application/json')) {
    try {
      data = await response.json()
    } catch {
      throw new ApiError(errorMessage(response.status), response.status)
    }
  } else {
    data = await response.text()
  }
  if (!response.ok) throw new ApiError(errorMessage(response.status, data), response.status)
  return data as T
}

export const api = {
  get accessToken() {
    return accessToken
  },
  async login(phone: string, password: string): Promise<AuthUser> {
    const data = await request<{ access_token: string }>('/auth/login', {
      method: 'POST',
      body: { phone: normalizePhone(phone), password },
    })
    accessToken = data.access_token
    return api.me()
  },
  register: (data: { first_name: string; last_name: string; phone: string; password: string }) =>
    request<AuthUser>('/auth/register', { method: 'POST', body: data }),
  me: () => request<AuthUser>('/auth/me', { authenticated: true }),
  refresh() {
    if (!refreshRequest) {
      refreshRequest = request<{ access_token: string }>('/auth/refresh', { method: 'POST' })
        .then((data) => {
          accessToken = data.access_token
        })
        .catch((error: unknown) => {
          accessToken = null
          throw error
        })
        .finally(() => {
          refreshRequest = null
        })
    }
    return refreshRequest
  },
  async logout() {
    await request<void>('/auth/logout', { method: 'POST' })
    accessToken = null
  },
  cities: () => request<City[]>('/workshops/cities'),
  specialties: () => request<Specialty[]>('/workshops/specialties'),
  mine: () => request<Workshop[]>('/workshops/mine', { authenticated: true }),
  list: (params: URLSearchParams) => request<Workshop[]>(`/workshops?${params}`),
  detail: (id: number) => request<Workshop>(`/workshops/${id}`),
  create: (data: unknown) =>
    request<Workshop>('/workshops', { method: 'POST', body: data, authenticated: true }),
  patch: (id: number, data: unknown) =>
    request<Workshop>(`/workshops/${id}`, { method: 'PATCH', body: data, authenticated: true }),
  uploadImage: (id: number, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<WorkshopImage>(`/workshops/${id}/images`, {
      method: 'POST',
      form,
      authenticated: true,
    })
  },
  setCover: (id: number, imageId: number) =>
    request<Workshop>(`/workshops/${id}/images/${imageId}/cover`, {
      method: 'PUT',
      authenticated: true,
    }),
  deleteImage: (id: number, imageId: number) =>
    request<void>(`/workshops/${id}/images/${imageId}`, {
      method: 'DELETE',
      authenticated: true,
    }),
  schedule: (id: number) =>
    request<{ days: WorkingDay[] }>(`/workshops/${id}/schedule`, { authenticated: true }),
  saveSchedule: (id: number, days: ScheduleDayInput[]) =>
    request<{ days: WorkingDay[] }>(`/workshops/${id}/schedule`, {
      method: 'PUT',
      body: { days },
      authenticated: true,
    }),
  generateSlots: (id: number, from_date: string, to_date: string) =>
    request<{ created_count: number }>(`/workshops/${id}/slots/generate`, {
      method: 'POST',
      body: { from_date, to_date },
      authenticated: true,
    }),
  holidays: (id: number) =>
    request<Holiday[]>(`/workshops/${id}/holidays`, { authenticated: true }),
  createHoliday: (id: number, holiday_date: string, reason: string) =>
    request<Holiday>(`/workshops/${id}/holidays`, {
      method: 'POST',
      body: { holiday_date, reason: reason || null },
      authenticated: true,
    }),
  deleteHoliday: (id: number, holidayId: number) =>
    request<void>(`/workshops/${id}/holidays/${holidayId}`, {
      method: 'DELETE',
      authenticated: true,
    }),
  availability: (id: number, from_date: string, to_date: string) =>
    request<AvailabilitySlot[]>(
      `/workshops/${id}/availability?from_date=${from_date}&to_date=${to_date}`,
    ),
  workshopAppointments: (id: number, status = 'BOOKED') => {
    const params = new URLSearchParams({ status, limit: '200' })
    return request<ManagerAppointment[]>(`/workshops/${id}/appointments?${params}`, {
      authenticated: true,
    })
  },
  workshopReviews: (id: number) =>
    request<Review[]>(`/workshops/${id}/reviews`, { authenticated: true }),
  workshopRating: (id: number) =>
    request<WorkshopRating>(`/workshops/${id}/rating`, { authenticated: true }),
  createReview: (appointment_id: number, rating: number, comment: string | null) =>
    request<Review>('/reviews', {
      method: 'POST',
      body: { appointment_id, rating, comment },
      authenticated: true,
    }),
}
