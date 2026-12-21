import { api, request } from './api.js'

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

export const workshopApi = {
  cities: (): Promise<City[]> => api.listWorkshopCities(),
  specialties: (): Promise<Specialty[]> => api.listWorkshopSpecialties(),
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
  availability: (id: number, from: string, to: string): Promise<AvailabilitySlot[]> =>
    api.workshopAvailability(id, from, to),
}
