import { useCallback, useEffect, useMemo, useRef, useState, type MouseEvent, type ReactNode } from 'react'
import Auth from './Auth.tsx'
import WorkshopMap from './WorkshopMap'
import {
  ApiError,
  api,
  rolePath,
  type AuthUser,
  type AvailabilitySlot,
  type ManagerAppointment,
  type City,
  type Holiday,
  type Review,
  type Specialty,
  type Workshop,
  type WorkshopRating,
  type WorkingDay,
} from './api.ts'
import './App.css'

const WEEKDAYS = ['شنبه', 'یکشنبه', 'دوشنبه', 'سه‌شنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه']

interface FormState {
  name: string
  phone: string
  city_id: string
  address: string
  description: string
  change_deadline_hours: string
  specialty_ids: number[]
}

const emptyForm: FormState = {
  name: '',
  phone: '',
  city_id: '',
  address: '',
  description: '',
  change_deadline_hours: '12',
  specialty_ids: [],
}

function emptyDay(weekday: number): WorkingDay {
  return { weekday, open_time: '08:00', close_time: '16:00', slots: [] }
}

function normalizeWorkingDays(rows: WorkingDay[]): WorkingDay[] {
  const unique = new Map<number, WorkingDay>()
  for (const day of rows) {
    if (day.weekday >= 0 && day.weekday < WEEKDAYS.length && !unique.has(day.weekday)) {
      unique.set(day.weekday, day)
    }
  }
  return [...unique.values()].sort((a, b) => a.weekday - b.weekday)
}

function toLatinDigits(value: string) {
  return value.replace(/[۰-۹٠-٩]/g, (digit) =>
    String(digit.charCodeAt(0) - (digit >= '۰' ? 1776 : 1632)),
  )
}

function jalaliToGregorian(jy: number, jm: number, jd: number): [number, number, number] {
  jy += 1595
  let days = -355668 + 365 * jy + Math.floor(jy / 33) * 8 + Math.floor(((jy % 33) + 3) / 4)
  days += jd + (jm < 7 ? (jm - 1) * 31 : (jm - 7) * 30 + 186)
  let gy = 400 * Math.floor(days / 146097)
  days %= 146097
  if (days > 36524) {
    gy += 100 * Math.floor(--days / 36524)
    days %= 36524
    if (days >= 365) days++
  }
  gy += 4 * Math.floor(days / 1461)
  days %= 1461
  if (days > 365) {
    gy += Math.floor((days - 1) / 365)
    days = (days - 1) % 365
  }
  let gd = days + 1
  const leap = gy % 4 === 0 && (gy % 100 !== 0 || gy % 400 === 0)
  const monthDays = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
  let gm = 0
  while (gm < 12 && gd > monthDays[gm]) gd -= monthDays[gm++]
  return [gy, gm + 1, gd]
}

function parseJalaliDate(value: string): string | null {
  const normalized = toLatinDigits(value.trim()).replace(/[.-]/g, '/')
  const match = normalized.match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/)
  const compact = normalized.match(/^(\d{4})(\d{2})(\d{2})$/)
  if (!match && !compact) return null
  const values = match || compact!
  const jy = Number(values[1])
  const jm = Number(values[2])
  const jd = Number(values[3])
  if (jm < 1 || jm > 12 || jd < 1 || jd > (jm <= 6 ? 31 : jm <= 11 ? 30 : 30)) return null
  const [gy, gm, gd] = jalaliToGregorian(jy, jm, jd)
  const iso = `${gy}-${String(gm).padStart(2, '0')}-${String(gd).padStart(2, '0')}`
  const parts = new Intl.DateTimeFormat('en-u-ca-persian-nu-latn', {
    timeZone: 'UTC', year: 'numeric', month: 'numeric', day: 'numeric',
  }).formatToParts(new Date(`${iso}T00:00:00Z`))
  const result = Object.fromEntries(parts.map((part) => [part.type, Number(part.value)]))
  return result.year === jy && result.month === jm && result.day === jd ? iso : null
}

function jalaliDay(value: string) {
  const parts = new Intl.DateTimeFormat('en-u-ca-persian-nu-latn', {
    timeZone: 'UTC', year: 'numeric', month: 'numeric', day: 'numeric',
  }).formatToParts(new Date(`${value}T00:00:00Z`))
  return parts.find((part) => part.type === 'day')?.value ?? ''
}

function toForm(shop: Workshop): FormState {
  return {
    name: shop.name,
    phone: shop.phone,
    city_id: String(shop.city_id),
    address: shop.address,
    description: shop.description ?? '',
    change_deadline_hours: String(shop.change_deadline_hours),
    specialty_ids: shop.specialty_ids,
  }
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat('fa-IR', { dateStyle: 'medium' }).format(
    new Date(`${value}T00:00:00`),
  )
}

function NavIcon({ name }: { name: string }) {
  const paths: Record<string, ReactNode> = {
    grid: <><rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/></>,
    home: <path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/>,
    store: <><path d="M3 9h18l-2-6H5zM4 9v13h16V9"/><path d="M3 9v2a2 2 0 0 0 4 0 2 2 0 0 0 4 0 2 2 0 0 0 4 0 2 2 0 0 0 6 0V9"/></>,
    plus: <><path d="M12 5v14M5 12h14"/></>,
    calendar: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18"/></>,
    holidays: <><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M16 3v4M8 3v4M3 10h18M9 15h6"/></>,
    image: <><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L5 21"/></>,
    search: <><circle cx="10" cy="10" r="7"/><path d="m15 15 6 6"/></>,
    star: <path d="m12 2 3 6.6 7 .9-5.1 4.8 1.3 7L12 17.7 5.8 21.3l1.3-7L2 9.5l7-.9z"/>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/></>,
    wrench: <path d="M14.7 6.3a5 5 0 0 0-6.4 6.4L3 18l3 3 5.3-5.3a5 5 0 0 0 6.4-6.4l-3.1 3.1-3-3z"/>,
    user: <><circle cx="12" cy="7" r="3"/><path d="M5 21v-3a7 7 0 0 1 14 0v3"/></>,
    bell: <><path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9"/><path d="M10 21h4"/></>,
    close: <path d="m6 6 12 12M18 6 6 18"/>,
    logout: <><path d="M10 3H4v18h6m-2-9h13m-5-5 5 5-5 5"/></>,
  }
  return <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">{paths[name] ?? paths.grid}</svg>
}

interface PickerOption {
  value: string
  label: string
}

function SearchablePicker({
  id,
  label,
  options,
  value,
  onChange,
  placeholder,
  multiple = false,
  required = false,
  showAllOption = true,
  suggestFirst = false,
  startsWithQuery = false,
}: {
  id: string
  label: string
  options: PickerOption[]
  value: string | string[]
  onChange: (value: string | string[]) => void
  placeholder: string
  multiple?: boolean
  required?: boolean
  showAllOption?: boolean
  suggestFirst?: boolean
  startsWithQuery?: boolean
}) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const rootRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const selectedValues = Array.isArray(value) ? value : value ? [value] : []
  const selectedOptions = options.filter((option) => selectedValues.includes(option.value))
  const normalizedQuery = query.trim().toLocaleLowerCase()
  const filteredOptions = options.filter((option) => {
    const name = option.label.trim().toLocaleLowerCase()
    return startsWithQuery ? name.startsWith(normalizedQuery) : name.includes(normalizedQuery)
  })
  const displayValue = open
    ? query
    : multiple
      ? ''
      : selectedOptions[0]?.label ?? ''

  useEffect(() => {
    const closeOutside = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) {
        setOpen(false)
        setQuery('')
      }
    }
    document.addEventListener('pointerdown', closeOutside)
    return () => document.removeEventListener('pointerdown', closeOutside)
  }, [])

  useEffect(() => {
    inputRef.current?.setCustomValidity(
      required && selectedValues.length === 0 ? `${label} را از فهرست انتخاب کنید.` : '',
    )
  }, [label, required, selectedValues.length])

  function choose(option: PickerOption) {
    if (multiple) {
      onChange(
        selectedValues.includes(option.value)
          ? selectedValues.filter((item) => item !== option.value)
          : [...selectedValues, option.value],
      )
      setQuery('')
      inputRef.current?.focus()
      return
    }
    onChange(option.value)
    setOpen(false)
    setQuery('')
  }

  return (
    <div className="search-picker" ref={rootRef}>
      <input
        ref={inputRef}
        id={id}
        type="search"
        role="combobox"
        aria-label={label}
        aria-expanded={open}
        aria-controls={`${id}-options`}
        aria-autocomplete="list"
        aria-required={required}
        autoComplete="off"
        placeholder={placeholder}
        value={displayValue}
        onFocus={() => {
          setQuery('')
          setOpen(true)
        }}
        onChange={(event) => {
          setQuery(event.target.value)
          setOpen(true)
          if (!multiple) onChange('')
        }}
        onKeyDown={(event) => {
          if (event.key === 'Escape') {
            setOpen(false)
            setQuery('')
          } else if (event.key === 'Enter' && open && filteredOptions[0]) {
            event.preventDefault()
            choose(filteredOptions[0])
          }
        }}
      />
      {selectedOptions.length > 0 && multiple && (
        <div className="picker-chips" aria-label="انتخاب‌های ثبت‌شده">
          {selectedOptions.map((option) => (
            <button type="button" key={option.value} onClick={() => choose(option)}>
              {option.label}<span aria-hidden="true">×</span>
            </button>
          ))}
        </div>
      )}
      {open && (
        <div className="picker-options" id={`${id}-options`} role="listbox" aria-multiselectable={multiple}>
          {!required && !multiple && showAllOption && (
            <button type="button" role="option" aria-selected={selectedValues.length === 0} onClick={() => { onChange(''); setOpen(false); setQuery('') }}>
              همهٔ موارد
            </button>
          )}
          {filteredOptions.map((option, index) => {
            const selected = selectedValues.includes(option.value)
            return (
              <button
                type="button"
                role="option"
                aria-selected={selected}
                className={selected ? 'selected' : suggestFirst && query.trim() && index === 0 ? 'suggested' : ''}
                key={option.value}
                onClick={() => choose(option)}
              >
                {multiple && <span className="picker-check">{selected ? '✓' : ''}</span>}
                {option.label}
              </button>
            )
          })}
          {filteredOptions.length === 0 && <p className="picker-empty">موردی پیدا نشد.</p>}
        </div>
      )}
    </div>
  )
}

function App({ embedded = false }: { embedded?: boolean }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [routePath, setRoutePath] = useState(
    () => window.location.pathname.replace(/\/$/, '') || '/',
  )
  const [ready, setReady] = useState(false)
  const [openPopover, setOpenPopover] = useState<'notifications' | 'profile' | null>(null)
  const [activeSection, setActiveSection] = useState(() => window.location.hash.slice(1) || 'dashboard')
  const preview = new URLSearchParams(window.location.search).has('preview')
  const [message, setMessage] = useState<{
    text: string
    error: boolean
  } | null>(null)

  const [cities, setCities] = useState<City[]>([])
  const [specialties, setSpecialties] = useState<Specialty[]>([])
  const [mine, setMine] = useState<Workshop[]>([])
  const [directory, setDirectory] = useState<Workshop[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [form, setForm] = useState<FormState>(emptyForm)
  const [position, setPosition] = useState<[number, number] | null>(null)

  const [mineQuery, setMineQuery] = useState('')
  const [mineCity, setMineCity] = useState('')
  const [directoryQuery, setDirectoryQuery] = useState('')
  const [directoryCity, setDirectoryCity] = useState('')
  const [directorySpecialty, setDirectorySpecialty] = useState('')
  const [sortBy, setSortBy] = useState('id')

  const [days, setDays] = useState<WorkingDay[]>([])
  const [fromDate, setFromDate] = useState('')
  const [toDate, setToDate] = useState('')
  const [holidays, setHolidays] = useState<Holiday[]>([])
  const [holidayFrom, setHolidayFrom] = useState('')
  const [holidayTo, setHolidayTo] = useState('')
  const [holidayReason, setHolidayReason] = useState('')
  const [availability, setAvailability] = useState<AvailabilitySlot[]>([])
  const [availabilityShopId, setAvailabilityShopId] = useState<number | null>(null)
  const [availabilityFrom, setAvailabilityFrom] = useState('')
  const [availabilityTo, setAvailabilityTo] = useState('')
  const [bookedAppointments, setBookedAppointments] = useState<ManagerAppointment[]>([])
  const [appointmentsLoading, setAppointmentsLoading] = useState(false)
  const [appointmentsError, setAppointmentsError] = useState('')
  const [appointmentsAttempt, setAppointmentsAttempt] = useState(0)
  const [shopReviews, setShopReviews] = useState<Review[]>([])
  const [shopRating, setShopRating] = useState<WorkshopRating | null>(null)
  const [reviewsLoading, setReviewsLoading] = useState(false)
  const [reviewsError, setReviewsError] = useState('')
  const [reviewsAttempt, setReviewsAttempt] = useState(0)

  const selected = useMemo(
    () => mine.find((shop) => shop.id === selectedId) ?? null,
    [mine, selectedId],
  )
  const cityOptions = useMemo(
    () => cities.map((city) => ({ value: String(city.id), label: city.name })),
    [cities],
  )
  const specialtyOptions = useMemo(
    () => specialties.map((specialty) => ({ value: String(specialty.id), label: specialty.name })),
    [specialties],
  )
  const completion = selected
    ? Math.round(
        [selected.name, selected.phone, selected.city_id, selected.address, selected.description, selected.specialty_ids.length]
          .filter(Boolean).length / 6 * 100,
      )
    : 0
  const slotCapacity = days.reduce(
    (total, day) => total + day.slots.reduce((sum, slot) => sum + slot.capacity, 0),
    0,
  )

  const notify = useCallback((text: string, error = false) => {
    setMessage({ text, error })
    window.setTimeout(() => setMessage(null), 5000)
  }, [])

  const run = useCallback(
    async (action: () => Promise<void>, success?: string) => {
      try {
        await action()
        if (success) notify(success)
      } catch (error) {
        notify(
          error instanceof ApiError || error instanceof Error ? error.message : 'خطایی رخ داد.',
          true,
        )
      }
    },
    [notify],
  )

  const loadReferences = useCallback(async () => {
    const [cityRows, specialtyRows] = await Promise.all([api.cities(), api.specialties()])
    setCities(cityRows)
    setSpecialties(specialtyRows)
  }, [])

  const loadMine = useCallback(async () => {
    const rows = await api.mine()
    setMine(rows)
    setSelectedId((current) =>
      current && rows.some((row) => row.id === current) ? current : (rows[0]?.id ?? null),
    )
  }, [])

  const loadDirectory = useCallback(async () => {
    const params = new URLSearchParams()
    if (directoryQuery) params.set('q', directoryQuery)
    if (directoryCity) params.append('city_id', directoryCity)
    if (directorySpecialty) params.append('specialty_id', directorySpecialty)
    params.set('sort_by', sortBy)
    params.set('sort_order', 'asc')
    setDirectory(await api.list(params))
  }, [directoryQuery, directoryCity, directorySpecialty, sortBy])

  useEffect(() => {
    const onPopState = () => setRoutePath(window.location.pathname.replace(/\/$/, '') || '/')
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])

  useEffect(() => {
    if (!openPopover) return
    const closeOnEscape = (event: KeyboardEvent) => { if (event.key === 'Escape') setOpenPopover(null) }
    window.addEventListener('keydown', closeOnEscape)
    return () => window.removeEventListener('keydown', closeOnEscape)
  }, [openPopover])

  const navigate = useCallback((next: string) => {
    window.history.pushState({}, '', next)
    setRoutePath(next)
  }, [])

  useEffect(() => {
    void (async () => {
      try {
        await api.refresh()
        const current = await api.me()
        setUser(current)
        const target = rolePath(current.role)
        if (window.location.pathname.replace(/\/$/, '') !== target) {
          window.history.replaceState({}, '', target)
          setRoutePath(target)
        }
        await Promise.all([loadReferences(), loadMine(), loadDirectory()])
      } catch {
        // A new session needs login; reference lists remain public.
        await run(loadReferences)
      } finally {
        setReady(true)
      }
    })()
  }, [loadDirectory, loadMine, loadReferences, run])

  useEffect(() => {
    if (!selectedId) return
    let active = true
    void (async () => {
      try {
        const [schedule, holidayRows] = await Promise.all([
          api.schedule(selectedId),
          api.holidays(selectedId),
        ])
        if (!active) return
        setDays(normalizeWorkingDays(schedule.days))
        setHolidays(holidayRows)
      } catch (error) {
        if (active) notify(error instanceof Error ? error.message : 'خطایی رخ داد.', true)
      }
    })()
    return () => {
      active = false
    }
  }, [selectedId, notify])

  useEffect(() => {
    if (!selectedId) {
      setBookedAppointments([])
      setAppointmentsLoading(false)
      setAppointmentsError('')
      return
    }
    let active = true
    setAppointmentsLoading(true)
    setAppointmentsError('')
    api.workshopAppointments(selectedId)
      .then((rows) => { if (active) setBookedAppointments(rows) })
      .catch((error: unknown) => {
        if (active) {
          setBookedAppointments([])
          setAppointmentsError(error instanceof Error ? error.message : 'دریافت نوبت‌ها انجام نشد.')
        }
      })
      .finally(() => { if (active) setAppointmentsLoading(false) })
    return () => { active = false }
  }, [selectedId, appointmentsAttempt])

  useEffect(() => {
    if (!selectedId) {
      setShopReviews([])
      setShopRating(null)
      setReviewsLoading(false)
      setReviewsError('')
      return
    }
    let active = true
    setReviewsLoading(true)
    setReviewsError('')
    Promise.all([api.workshopReviews(selectedId), api.workshopRating(selectedId)])
      .then(([rows, rating]) => {
        if (active) {
          setShopReviews(rows)
          setShopRating(rating)
        }
      })
      .catch((error: unknown) => {
        if (active) {
          setShopReviews([])
          setShopRating(null)
          setReviewsError(error instanceof Error ? error.message : 'دریافت نظرات انجام نشد.')
        }
      })
      .finally(() => { if (active) setReviewsLoading(false) })
    return () => { active = false }
  }, [selectedId, reviewsAttempt])

  function chooseShop(shop: Workshop, managed: boolean) {
    setSelectedId(managed ? shop.id : null)
    setForm(toForm(shop))
    setPosition([shop.latitude, shop.longitude])
    document.getElementById('register')?.scrollIntoView({ behavior: 'smooth' })
  }

  function startNewShop() {
    setSelectedId(null)
    setForm(emptyForm)
    setPosition(null)
    document.getElementById('register')?.scrollIntoView({ behavior: 'smooth' })
  }

  function viewMap(shop: Workshop) {
    setPosition([shop.latitude, shop.longitude])
    document.getElementById('register')?.scrollIntoView({ behavior: 'smooth' })
  }

  async function handleAuthenticated(profile: AuthUser) {
    setUser(profile)
    const target = rolePath(profile.role)
    window.history.pushState({}, '', target)
    setRoutePath(target)
    await Promise.all([loadMine(), loadDirectory()])
    notify('خوش آمدید.')
  }

  async function handleLogout() {
    await run(async () => {
      await api.logout()
      setUser(null)
      setMine([])
      setSelectedId(null)
      setForm(emptyForm)
      setPosition(null)
      setDays([])
      setHolidays([])
      setOpenPopover(null)
      if (embedded && window.top) {
        window.top.location.assign('/login')
      } else {
        navigate('/login')
      }
    })
  }

  function navigateSection(event: MouseEvent<HTMLElement>) {
    const link = (event.target as HTMLElement).closest<HTMLAnchorElement>('a[href^="#"]')
    if (!link) return
    const target = document.getElementById(link.hash.slice(1))
    if (!target) return
    event.preventDefault()
    setOpenPopover(null)
    setActiveSection(link.hash.slice(1))
    window.history.replaceState({}, '', link.hash)
    target.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  function updateForm<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  async function saveWorkshop() {
    if (!form.city_id) return notify('شهر را از فهرست انتخاب کنید.', true)
    const payload: Record<string, unknown> = {
      name: form.name,
      phone: form.phone,
      city_id: Number(form.city_id),
      address: form.address,
      description: form.description || null,
      change_deadline_hours: Number(form.change_deadline_hours),
      specialty_ids: form.specialty_ids,
    }
    if (position) {
      payload.latitude = position[0]
      payload.longitude = position[1]
    }
    await run(async () => {
      const saved = selectedId ? await api.patch(selectedId, payload) : await api.create(payload)
      await loadMine()
      setSelectedId(saved.id)
      setForm(toForm(saved))
      setPosition([saved.latitude, saved.longitude])
      notify(selectedId ? 'تعمیرگاه بهروز شد.' : 'تعمیرگاه ثبت شد.')
    })
  }

  async function handleImages(files: FileList | null) {
    if (!selectedId || !files?.length) {
      notify('ابتدا تعمیرگاه را ذخیره و انتخاب کنید.', true)
      return
    }
    await run(async () => {
      for (const file of Array.from(files)) await api.uploadImage(selectedId, file)
      await loadMine()
      notify('تصاویر بارگذاری شدند.')
    })
  }

  async function saveSchedule() {
    if (!selectedId) return notify('ابتدا تعمیرگاهی را انتخاب کنید.', true)
    const activeDays = normalizeWorkingDays(days).filter((day) => day.slots.length > 0)
    if (
      activeDays.some((day) =>
        day.slots.some((slot) => {
          const start = new Date(`1970-01-01T${slot.start_time}`).getTime()
          const end = new Date(`1970-01-01T${slot.end_time}`).getTime()
          return end - start !== 4 * 60 * 60 * 1000
        }),
      )
    ) {
      return notify('هر بازهٔ نوبت باید دقیقاً ۴ ساعت باشد.', true)
    }
    await run(async () => {
      const payload = [...activeDays].sort((a, b) => a.weekday - b.weekday).map((day) => ({
        weekday: day.weekday,
        open_time: day.open_time,
        close_time: day.close_time,
        slots: day.slots.map((slot) => ({
          start_time: slot.start_time,
          end_time: slot.end_time,
          capacity: slot.capacity,
        })),
      }))
      const result = await api.saveSchedule(selectedId, payload)
      setDays(normalizeWorkingDays(result.days))
      notify('برنامهٔ کاری ذخیره شد.')
    })
  }

  async function generate() {
    const from = parseJalaliDate(fromDate)
    const to = parseJalaliDate(toDate)
    if (!selectedId || !from || !to) return notify('تاریخ شروع و پایان را به شمسی و با قالب ۱۴۰۵/۰۹/۱۶ وارد کنید.', true)
    if (to < from) return notify('تاریخ پایان باید بعد از تاریخ شروع باشد.', true)
    await run(async () => {
      const result = await api.generateSlots(selectedId, from, to)
      notify(`${result.created_count} نوبت ایجاد شد.`)
    })
  }

  async function addHoliday() {
    if (!selectedId) return notify('ابتدا تعمیرگاهی را انتخاب کنید.', true)
    const from = parseJalaliDate(holidayFrom)
    const to = parseJalaliDate(holidayTo)
    if (!from || !to) return notify('تاریخ شروع و پایان را به شمسی و با قالب ۱۴۰۴/۰۱/۰۱ وارد کنید.', true)
    if (to < from) return notify('تاریخ پایان باید بعد از تاریخ شروع باشد.', true)
    const dateList: string[] = []
    const cursor = new Date(`${from}T00:00:00Z`)
    const end = new Date(`${to}T00:00:00Z`)
    while (cursor <= end) {
      dateList.push(cursor.toISOString().slice(0, 10))
      cursor.setUTCDate(cursor.getUTCDate() + 1)
    }
    await run(async () => {
      const created: Holiday[] = []
      for (const date of dateList) {
        created.push(await api.createHoliday(selectedId, date, holidayReason))
      }
      setHolidays((current) => [...current, ...created].sort((a, b) => a.holiday_date.localeCompare(b.holiday_date)))
      setHolidayFrom('')
      setHolidayTo('')
      setHolidayReason('')
      notify(`${created.length} روز از تعطیلات ثبت شد.`)
    })
  }

  async function checkAvailability(shopId: number) {
    const from = parseJalaliDate(availabilityFrom)
    const to = parseJalaliDate(availabilityTo)
    if (!from || !to) return notify('بازهٔ تاریخ را به شمسی و با قالب ۱۴۰۵/۰۹/۱۶ وارد کنید.', true)
    if (to < from) return notify('تاریخ پایان باید بعد از تاریخ شروع باشد.', true)
    await run(async () => {
      setAvailabilityShopId(shopId)
      setAvailability(await api.availability(shopId, from, to))
    })
  }

  const filteredMine = mine.filter((shop) => {
    const query = mineQuery.trim()
    return (!query || shop.name.includes(query)) && (!mineCity || String(shop.city_id) === mineCity)
  })
  const missingWeekday = WEEKDAYS.findIndex((_, weekday) => !days.some((day) => day.weekday === weekday))

  if (!ready)
    return (
      <div className="app">
        <main>در حال بارگذاری…</main>
      </div>
    )

  if (!user && !preview) {
    return (
      <Auth
        key={routePath}
        signup={routePath === '/signup'}
        navigate={navigate}
        onAuthenticated={handleAuthenticated}
      />
    )
  }

  return (
    <div className="app">
      <header className="topbar">
        <a className="brand" href="#dashboard">
          <img src="/images/wrench-logo.png" alt="" />
          مکامن
        </a>
        <div className="dashboard-heading"><strong>به مکامن خوش آمدید</strong></div>
        <div className="search">
          <span aria-hidden="true">⌕</span>
          <input
            type="search"
            value={directoryQuery}
            onChange={(e) => setDirectoryQuery(e.target.value)}
            placeholder="جستجو در تعمیرگاه‌ها و خدمات"
            aria-label="جستجو"
          />
        </div>
        <div className="topbar-popover">
          <button
            className="top-icon"
            type="button"
            aria-label="اعلان‌ها"
            aria-expanded={openPopover === 'notifications'}
            aria-controls="workshop-notifications"
            onClick={() => setOpenPopover('notifications')}
          >
            <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
              <path d="M18 8a6 6 0 0 0-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9" />
              <path d="M10 21h4" />
            </svg>
          </button>
        </div>
        <div className="topbar-popover">
          <button
            className="top-icon profile-icon"
            type="button"
            aria-label="حساب کاربری"
            aria-expanded={openPopover === 'profile'}
            aria-controls="workshop-profile"
            onClick={() => setOpenPopover('profile')}
          >
            <svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round">
              <circle cx="12" cy="8" r="3.5" />
              <path d="M5 20v-1a7 7 0 0 1 14 0v1" />
            </svg>
          </button>
        </div>
      </header>
      {openPopover && (
        <div className="manager-dialog-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) setOpenPopover(null) }}>
          {openPopover === 'profile' ? (
            <section className="manager-dialog profile-dialog" id="workshop-profile" role="dialog" aria-modal="true" aria-labelledby="manager-profile-title">
              <div className="manager-dialog-heading">
                <h2 id="manager-profile-title">پروفایل</h2>
                <button type="button" className="manager-dialog-close" aria-label="بستن" onClick={() => setOpenPopover(null)}><NavIcon name="close" /></button>
              </div>
              <div className="manager-profile-details">
                <span className="manager-profile-avatar"><NavIcon name="user" /></span>
                <strong>{user ? `${user.first_name} ${user.last_name}` : 'حساب نمایشی'}</strong>
                {user && <span dir="ltr">{user.phone}</span>}
                <span className="manager-profile-role">مدیر تعمیرگاه</span>
              </div>
              <button type="button" className="manager-logout-button" onClick={() => void handleLogout()}>
                <NavIcon name="logout" />خروج از حساب
              </button>
            </section>
          ) : (
            <section className="manager-dialog notifications-dialog" id="workshop-notifications" role="dialog" aria-modal="true" aria-labelledby="manager-notifications-title">
              <div className="manager-dialog-heading">
                <h2 id="manager-notifications-title">اعلان‌ها</h2>
                <button type="button" className="manager-dialog-close" aria-label="بستن" onClick={() => setOpenPopover(null)}><NavIcon name="close" /></button>
              </div>
              <div className="manager-notifications-empty">
                <NavIcon name="bell" />
                <p>اعلان جدیدی ندارید.</p>
                <p className="api-note">اعلان‌های نوبت (رزرو، لغو و تغییر زمان) برای مالک خودرو ثبت می‌شوند؛ برای پیگیری از بخش «نوبت‌های رزروشده» و «نظرات مالکان خودرو» استفاده کنید.</p>
              </div>
            </section>
          )}
        </div>
      )}
      <aside className="sidebar" aria-label="منوی مدیریت تعمیرگاه">
        <div className="side-caption">مدیریت تعمیرگاه</div>
        <nav className="nav" onClick={navigateSection}>
          <a className={activeSection === 'dashboard' ? 'active' : ''} aria-current={activeSection === 'dashboard' ? 'location' : undefined} href="#dashboard">
            <b><NavIcon name="grid" /></b>نمای کلی
          </a>
          <a className={activeSection === 'my-workshops' ? 'active' : ''} aria-current={activeSection === 'my-workshops' ? 'location' : undefined} href="#my-workshops">
            <b><NavIcon name="store" /></b>تعمیرگاه‌های من
          </a>
          <a className={activeSection === 'appointments' ? 'active' : ''} aria-current={activeSection === 'appointments' ? 'location' : undefined} href="#appointments">
            <b><NavIcon name="calendar" /></b>نوبت‌های رزروشده
          </a>
          <a className={activeSection === 'reviews' ? 'active' : ''} aria-current={activeSection === 'reviews' ? 'location' : undefined} href="#reviews">
            <b><NavIcon name="star" /></b>نظرات مالکان خودرو
          </a>
          <a className={activeSection === 'register' ? 'active' : ''} aria-current={activeSection === 'register' ? 'location' : undefined} href="#register">
            <b><NavIcon name="plus" /></b>ثبت تعمیرگاه
          </a>
          <a className={activeSection === 'schedule' || activeSection === 'slots' ? 'active' : ''} aria-current={activeSection === 'schedule' || activeSection === 'slots' ? 'location' : undefined} href="#schedule">
            <b><NavIcon name="calendar" /></b>برنامه کاری
          </a>
          <a className={activeSection === 'holidays' ? 'active' : ''} aria-current={activeSection === 'holidays' ? 'location' : undefined} href="#holidays">
            <b><NavIcon name="holidays" /></b>تعطیلات
          </a>
          <a className={activeSection === 'photos' ? 'active' : ''} aria-current={activeSection === 'photos' ? 'location' : undefined} href="#photos">
            <b><NavIcon name="image" /></b>تصاویر
          </a>
        </nav>
        <div className="side-caption">فهرست عمومی</div>
        <nav className="nav" onClick={navigateSection}>
          <a className={activeSection === 'directory' ? 'active' : ''} aria-current={activeSection === 'directory' ? 'location' : undefined} href="#directory">
            <b><NavIcon name="search" /></b>همهٔ تعمیرگاه‌ها
          </a>
          <a className={activeSection === 'specialties' ? 'active' : ''} aria-current={activeSection === 'specialties' ? 'location' : undefined} href="#specialties">
            <b><NavIcon name="wrench" /></b>تخصص‌ها
          </a>
        </nav>
        <div className="account">
          <span className="account-avatar"><NavIcon name="user" /></span>
          <strong>{user ? `${user.first_name} ${user.last_name}` : 'حساب نمایشی'}</strong>
          <button type="button" className="account-profile-link" onClick={() => setOpenPopover('profile')}>مشاهده حساب کاربری</button>
        </div>
        <nav className="mobile-nav" aria-label="دسترسی سریع" onClick={navigateSection}>
          <a href="#dashboard" aria-current={activeSection === 'dashboard' ? 'page' : undefined}>
            <b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z" /></svg></b><span>خانه</span>
          </a>
          <a href="#slots" aria-current={activeSection === 'slots' || activeSection === 'schedule' ? 'page' : undefined}>
            <b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18" /></svg></b><span>نوبت‌ها</span>
          </a>
          <a href="#specialties" aria-current={activeSection === 'specialties' ? 'page' : undefined}>
            <b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M14.7 6.3a5 5 0 0 0-6.4 6.4L3 18l3 3 5.3-5.3a5 5 0 0 0 6.4-6.4l-3.1 3.1-3-3z" /></svg></b><span>خدمات</span>
          </a>
          <a href="#register" aria-current={activeSection === 'register' ? 'page' : undefined}>
            <b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="8" r="3.5" /><path d="M5 21v-1a7 7 0 0 1 14 0v1" /></svg></b><span>پروفایل</span>
          </a>
        </nav>
      </aside>
      <main id="dashboard">
        <section className="mobile-overview" aria-label="خلاصهٔ تعمیرگاه">
          <article className="completion-card">
            <div className="completion-head">
              <strong>{selected?.name ?? 'تعمیرگاه من'}</strong>
              <span className="completion-status"><i />{completion === 100 ? 'تکمیل شده' : 'در حال تکمیل'}</span>
            </div>
            <p>با تکمیل مشخصات، تعمیرگاه شما برای مالکان خودرو قابل نمایش خواهد بود.</p>
            <progress max="100" value={completion} aria-label="درصد تکمیل اطلاعات تعمیرگاه" />
            <div className="completion-foot">
              <span>میزان تکمیل اطلاعات</span><b>{completion}٪</b>
            </div>
            <a className="completion-action" href="#register" onClick={selected ? undefined : startNewShop}>
              تکمیل اطلاعات تعمیرگاه <span aria-hidden="true">←</span>
            </a>
          </article>
          <div className="mobile-section-title"><h2>نمای کلی تعمیرگاه</h2></div>
          <div className="mobile-stats">
            <article><strong>{mine.length}</strong><span>تعمیرگاه‌های من</span></article>
            <article><strong>{selected?.specialty_ids.length ?? 0}</strong><span>خدمات ثبت‌شده</span></article>
            <article><strong>{slotCapacity}</strong><span>ظرفیت نوبت‌ها</span></article>
          </div>
          <div className="mobile-section-title"><h2>دسترسی سریع</h2></div>
          <div className="mobile-shortcuts">
            <a href="#schedule"><b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18M8 14h2M14 14h2M8 18h2" /></svg></b><span>برنامه کاری</span></a>
            <a href="#register"><b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="m15 5 4 4M4 20l4.5-1 11-11a2.1 2.1 0 0 0-3-3l-11 11z" /></svg></b><span>اطلاعات تعمیرگاه</span></a>
            <a href="#register"><b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z" /><circle cx="12" cy="10" r="2.5" /></svg></b><span>آدرس و موقعیت</span></a>
            <a href="#specialties"><b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><path d="M14.7 6.3a5 5 0 0 0-6.4 6.4L3 18l3 3 5.3-5.3a5 5 0 0 0 6.4-6.4l-3.1 3.1-3-3z" /></svg></b><span>تخصص‌ها و خدمات</span></a>
          </div>
          <div className="mobile-section-title mobile-settings-title">
            <h2>تنظیمات تعمیرگاه</h2>
            <a href="#my-workshops">مشاهدهٔ همه</a>
          </div>
          <div className="mobile-settings">
            <a href="#photos"><b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="6" width="18" height="15" rx="2" /><circle cx="12" cy="13.5" r="3.5" /><path d="m8 6 1-3h6l1 3" /></svg></b><span><strong>تصاویر تعمیرگاه</strong><small>تصویر کاور و عکس‌های تعمیرگاه</small></span><i>افزودن ›</i></a>
            <a href="#slots"><b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="9" /><path d="M12 7v5l3 2" /></svg></b><span><strong>ظرفیت و نوبت‌ها</strong><small>ساخت نوبت در بازهٔ زمانی</small></span><i>مدیریت ›</i></a>
            <a href="#schedule"><b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18" /></svg></b><span><strong>برنامهٔ کاری</strong><small>ساعت و ظرفیت هر روز</small></span><i>ویرایش ›</i></a>
            <a href="#holidays"><b><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round"><rect x="3" y="5" width="18" height="16" rx="2" /><path d="M16 3v4M8 3v4M3 10h18M9 15h6" /></svg></b><span><strong>تعطیلات</strong><small>ثبت و مدیریت روزهای تعطیل</small></span><i>مدیریت ›</i></a>
          </div>
        </section>
        <div className="heading-row">
          <div>
            <p className="hello">
              {user ? `سلام، ${user.first_name} عزیز` : 'پیشنمایش رابط کاربری'}
            </p>
            <h1 className="page-title">مدیریت تعمیرگاه‌ها</h1>
            <p className="intro">
              اطلاعات، برنامهٔ کاری و تعطیلات هر تعمیرگاه را جداگانه مدیریت کنید.
            </p>
          </div>
          <div className="heading-actions">
            <a href="#register" className="primary" onClick={startNewShop}>
              ＋ ثبت تعمیرگاه جدید
            </a>
            <a href="#my-workshops" className="secondary">
              مشاهدهٔ تعمیرگاه‌های من
            </a>
          </div>
        </div>
        <section className="hero" aria-label="خلاصهٔ مدیریت">
          <div>
            <h2>همه‌چیز برای مدیریت تعمیرگاه‌ها در یک‌جا</h2>
            <p>
              هر تعمیرگاه تنظیمات، برنامهٔ هفتگی، ظرفیت نوبت و تعطیلات مستقل دارد. تغییرات برای
              تعمیرگاهی ذخیره می‌شود که انتخاب کرده است.
            </p>
            <div className="hero-actions">
              <a className="primary" href="#register">
                افزودن تعمیرگاه
              </a>
              <a className="quiet" href="#schedule">
                تنظیم برنامهٔ کاری
              </a>
            </div>
          </div>
          <div className="hero-stat">
            <div className="mini-stat">
              <small>تعمیرگاه‌های من</small>
              <strong>{mine.length}</strong>
            </div>
            <div className="mini-stat">
              <small>تعطیلات ثبت‌شده</small>
              <strong>{holidays.length}</strong>
            </div>
          </div>
        </section>

        <section className="section" id="my-workshops">
          <div className="section-head">
            <div>
              <h2>تعمیرگاه‌های من</h2>
              <p>همهٔ تعمیرگاه‌هایی که با حساب شما ثبت شده‌اند.</p>
            </div>
            <a href="#register" className="secondary" onClick={startNewShop}>
              ＋ تعمیرگاه جدید
            </a>
          </div>
          <div className="toolbar card">
            <div className="control searchbox">
              <label htmlFor="mine-q">جستجو در تعمیرگاه‌های من</label>
              <input
                id="mine-q"
                type="search"
                value={mineQuery}
                onChange={(e) => setMineQuery(e.target.value)}
                placeholder="نام تعمیرگاه"
              />
            </div>
            <div className="control">
              <label htmlFor="mine-city">فیلتر شهر</label>
              <SearchablePicker
                id="mine-city"
                label="فیلتر شهر"
                options={cityOptions}
                value={mineCity}
                onChange={(value) => setMineCity(typeof value === 'string' ? value : '')}
                placeholder="جستجو یا انتخاب شهر"
                showAllOption={false}
              />
            </div>
          </div>
          <div className="workshop-grid">
            {filteredMine.map((shop) => (
              <article className="workshop-card card" key={shop.id}>
                <div className="workshop-cover">⌂</div>
                <div className="workshop-info">
                  <h3 className="workshop-name">{shop.name}</h3>
                  <span className={`status ${shop.is_active ? '' : 'inactive'}`}>
                    <i className="dot" />
                    {shop.is_active ? 'فعال' : 'غیرفعال'}
                  </span>
                  <p className="meta">
                    ⌖ {cities.find((city) => city.id === shop.city_id)?.name ?? shop.city_id}،{' '}
                    {shop.address}
                  </p>
                  <p className="meta" dir="ltr">
                    ☎ {shop.phone}
                  </p>
                  <div className="chips">
                    <span className="chip">
                      {shop.owner.first_name} {shop.owner.last_name}
                    </span>
                    <span className="chip">{shop.specialty_ids.length} تخصص</span>
                  </div>
                </div>
                <div className="card-bottom">
                  <span className="deadline">
                    مهلت تغییر نوبت: {shop.change_deadline_hours} ساعت
                  </span>
                  <div className="card-actions">
                    <button className="secondary" onClick={() => chooseShop(shop, true)}>
                      ویرایش اطلاعات
                    </button>
                    <button className="primary" onClick={() => chooseShop(shop, true)}>
                      مدیریت برنامه
                    </button>
                  </div>
                </div>
              </article>
            ))}
            {filteredMine.length === 0 && (
              <p className="api-note">
                {preview
                  ? 'برای نمایش تعمیرگاه‌ها وارد حساب مدیر شوید.'
                  : 'تعمیرگاهی یافت نشد. تعمیرگاه جدید ثبت کنید.'}
              </p>
            )}
          </div>
        </section>

        <section className="section" id="appointments">
          <div className="section-head">
            <div>
              <h2>نوبت‌های رزروشده</h2>
              <p>نوبت‌های ثبت‌شده برای تعمیرگاه انتخاب‌شده را مشاهده کنید.</p>
            </div>
            <div className="section-tools">
              <button
                type="button"
                className="secondary"
                onClick={() => setAppointmentsAttempt((attempt) => attempt + 1)}
                disabled={!selectedId || appointmentsLoading}
              >
                {appointmentsLoading ? 'در حال دریافت…' : 'به‌روزرسانی'}
              </button>
            </div>
          </div>
          <div className="toolbar card appointments-toolbar">
            <div className="control">
              <label htmlFor="appointments-workshop">تعمیرگاه</label>
              <select
                id="appointments-workshop"
                value={selectedId ?? ''}
                onChange={(event) => setSelectedId(event.target.value ? Number(event.target.value) : null)}
                disabled={mine.length === 0}
              >
                {mine.length === 0 && <option value="">تعمیرگاهی ثبت نشده است</option>}
                {mine.map((shop) => <option key={shop.id} value={shop.id}>{shop.name}</option>)}
              </select>
            </div>
          </div>
          {appointmentsError && (
            <div className="api-note appointments-error" role="alert">
              <span>{appointmentsError}</span>
              <button type="button" className="quiet" onClick={() => setAppointmentsAttempt((attempt) => attempt + 1)}>
                تلاش دوباره
              </button>
            </div>
          )}
          {!appointmentsError && !selectedId && (
            <p className="api-note">برای دیدن نوبت‌ها ابتدا یک تعمیرگاه ثبت یا انتخاب کنید.</p>
          )}
          {!appointmentsError && selectedId && appointmentsLoading && (
            <p className="api-note" role="status">در حال دریافت نوبت‌های رزروشده…</p>
          )}
          {!appointmentsError && selectedId && !appointmentsLoading && bookedAppointments.length === 0 && (
            <p className="api-note">برای این تعمیرگاه نوبت رزروشده‌ای وجود ندارد.</p>
          )}
          {!appointmentsError && bookedAppointments.length > 0 && (
            <div className="appointment-list">
              {bookedAppointments.map((appointment) => (
                <article className="card manager-appointment-card" key={appointment.id}>
                  <div className="appointment-card-head">
                    <div>
                      <h3>{appointment.customer.first_name} {appointment.customer.last_name}</h3>
                      <a href={`tel:${appointment.customer.phone}`} dir="ltr">{appointment.customer.phone}</a>
                    </div>
                    <span className="status"><i className="dot" />رزروشده</span>
                  </div>
                  <div className="appointment-details">
                    <span><small>خودرو</small><strong>{appointment.vehicle.brand} {appointment.vehicle.model}</strong></span>
                    <span><small>پلاک</small><strong dir="ltr">{appointment.vehicle.plate_number}</strong></span>
                    <span><small>تاریخ</small><strong>{formatDate(appointment.slot_date)}</strong></span>
                    <span><small>ساعت</small><strong dir="ltr">{appointment.start_time.slice(0, 5)} تا {appointment.end_time.slice(0, 5)}</strong></span>
                  </div>
                  {(appointment.customer_note || appointment.shop_note) && (
                    <div className="appointment-notes">
                      {appointment.customer_note && <p><b>یادداشت مالک خودرو:</b> {appointment.customer_note}</p>}
                      {appointment.shop_note && <p><b>یادداشت تعمیرگاه:</b> {appointment.shop_note}</p>}
                    </div>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>

        <section className="section" id="reviews">
          <div className="section-head">
            <div>
              <h2>نظرات مالکان خودرو</h2>
              <p>امتیاز و نظرهای ثبت‌شده برای تعمیرگاه انتخاب‌شده.</p>
            </div>
            <div className="section-tools">
              {shopRating && shopRating.review_count > 0 && (
                <span className="chip">
                  میانگین {shopRating.average_rating.toLocaleString('fa-IR', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} از ۵ · {shopRating.review_count.toLocaleString('fa-IR')} نظر
                </span>
              )}
              <button
                type="button"
                className="secondary"
                onClick={() => setReviewsAttempt((attempt) => attempt + 1)}
                disabled={!selectedId || reviewsLoading}
              >
                {reviewsLoading ? 'در حال دریافت…' : 'به‌روزرسانی'}
              </button>
            </div>
          </div>
          {reviewsError && (
            <div className="api-note appointments-error" role="alert">
              <span>{reviewsError}</span>
              <button type="button" className="quiet" onClick={() => setReviewsAttempt((attempt) => attempt + 1)}>
                تلاش دوباره
              </button>
            </div>
          )}
          {!reviewsError && !selectedId && (
            <p className="api-note">برای دیدن نظرات ابتدا یک تعمیرگاه ثبت یا انتخاب کنید.</p>
          )}
          {!reviewsError && selectedId && reviewsLoading && (
            <p className="api-note" role="status">در حال دریافت نظرات…</p>
          )}
          {!reviewsError && selectedId && !reviewsLoading && shopReviews.length === 0 && (
            <p className="api-note">هنوز نظری برای این تعمیرگاه ثبت نشده است.</p>
          )}
          {!reviewsError && shopReviews.length > 0 && (
            <div className="appointment-list">
              {shopReviews.map((review) => (
                <article className="card manager-appointment-card" key={review.id}>
                  <div className="appointment-card-head">
                    <div>
                      <h3>{'★'.repeat(review.rating)}{'☆'.repeat(5 - review.rating)}</h3>
                      <small>{formatDate(review.created_at.slice(0, 10))}</small>
                    </div>
                    <span className="status"><i className="dot" />امتیاز {review.rating.toLocaleString('fa-IR')} از ۵</span>
                  </div>
                  {review.comment && (
                    <div className="appointment-notes"><p>{review.comment}</p></div>
                  )}
                </article>
              ))}
            </div>
          )}
        </section>

        <section className="section" id="register">
          <div className="section-head">
            <div>
              <h2>ثبت یا ویرایش تعمیرگاه</h2>
              <p>هر بار یک تعمیرگاه را انتخاب یا ثبت کنید؛ اطلاعات شعبه‌ها از هم جدا می‌ماند.</p>
            </div>
            <span className="chip">{selected ? `ویرایش: ${selected.name}` : 'فرم تعمیرگاه'}</span>
          </div>
          <form
            className="form-grid card"
            onSubmit={(event) => {
              event.preventDefault()
              void saveWorkshop()
            }}
          >
            <div className="field">
              <label htmlFor="shop-name">نام تعمیرگاه</label>
              <input
                id="shop-name"
                value={form.name}
                onChange={(e) => updateForm('name', e.target.value)}
                required
                maxLength={150}
              />
            </div>
            <div className="field">
              <label htmlFor="shop-phone">شماره تماس</label>
              <input
                id="shop-phone"
                type="tel"
                value={form.phone}
                onChange={(e) => updateForm('phone', e.target.value)}
                required
                dir="ltr"
                placeholder="02112345678"
              />
            </div>
            <div className="field">
              <label htmlFor="shop-city">شهر</label>
              <SearchablePicker
                id="shop-city"
                label="شهر"
                options={cityOptions}
                value={form.city_id}
                onChange={(value) => updateForm('city_id', typeof value === 'string' ? value : '')}
                placeholder="نام شهر را جستجو کنید"
                showAllOption={false}
                required
              />
            </div>
            <div className="field">
              <label htmlFor="change-deadline">مهلت تغییر یا لغو نوبت (ساعت)</label>
              <input
                id="change-deadline"
                type="number"
                min="0"
                max="32767"
                value={form.change_deadline_hours}
                onChange={(e) => updateForm('change_deadline_hours', e.target.value)}
              />
            </div>
            <div className="field full">
              <label htmlFor="shop-address">نشانی</label>
              <textarea
                id="shop-address"
                value={form.address}
                onChange={(e) => updateForm('address', e.target.value)}
                required
                maxLength={2000}
              />
            </div>
            <div className="field full">
              <label htmlFor="shop-description">دربارهٔ تعمیرگاه</label>
              <textarea
                id="shop-description"
                value={form.description}
                onChange={(e) => updateForm('description', e.target.value)}
                maxLength={2000}
              />
            </div>
            <div className="field full">
              <span className="legend">موقعیت روی نقشه</span>
              <WorkshopMap position={position} onPick={setPosition} />
              <small>اگر نقطه‌ای انتخاب نشود، سرور مختصات را از نشانی پیدا می‌کند.</small>
            </div>
            <div className="field full" id="specialties">
              <label htmlFor="shop-specialties">تخصص‌ها</label>
              <SearchablePicker
                id="shop-specialties"
                label="تخصص‌ها"
                options={specialtyOptions}
                value={form.specialty_ids.map(String)}
                onChange={(value) => updateForm('specialty_ids', Array.isArray(value) ? value.map(Number) : [])}
                placeholder="تخصص را جستجو کنید و انتخاب کنید"
                multiple
                suggestFirst
                startsWithQuery
              />
            </div>
            <div className="field-actions">
              <button className="primary" type="submit">
                {selected ? 'ذخیرهٔ تغییرات' : 'ذخیرهٔ تعمیرگاه'}
              </button>
              <button
                className="quiet"
                type="button"
                onClick={() => {
                  setForm(emptyForm)
                  setPosition(null)
                }}
              >
                پاک کردن فرم
              </button>
            </div>
          </form>
        </section>

        <section className="section" id="photos">
          <div className="section-head">
            <div>
              <h2>تصاویر تعمیرگاه</h2>
              <p>
                تصاویر به تعمیرگاه انتخابشده تعلق دارند و مدیر میتواند کاور را تعیین یا حذف کند.
              </p>
            </div>
            <span className="chip">{selected?.name ?? 'تعمیرگاهی انتخاب نشده'}</span>
          </div>
          <div className="photo-layout">
            <div className="list-card card">
              <h3>کاور تعمیرگاه</h3>
              <div className="photo-hero">
                {selected?.images.find((image) => image.is_cover) ? (
                  <img
                    src={selected.images.find((image) => image.is_cover)!.url}
                    alt="کاور تعمیرگاه"
                  />
                ) : (
                  <span className="photo-placeholder">
                    <b>تصویر کاور تعمیرگاه</b>با بارگذاری تصویر، پیشنمایش اینجا نمایش داده میشود.
                  </span>
                )}
                <span className="cover-label">کاور فعلی</span>
              </div>
              <div className="photo-grid">
                {selected?.images.map((image) => (
                  <div className="photo-thumb" key={image.id}>
                    <img src={image.url} alt="" />
                    {image.is_cover && <span className="cover-label">کاور</span>}
                    <button
                      type="button"
                      aria-label="حذف تصویر"
                      onClick={() =>
                        void run(async () => {
                          await api.deleteImage(selected.id, image.id)
                          await loadMine()
                        })
                      }
                    >
                      ×
                    </button>
                    <button
                      type="button"
                      aria-label="انتخاب به عنوان کاور"
                      style={{ right: 5, left: 'auto', color: 'var(--navy)' }}
                      onClick={() =>
                        void run(async () => {
                          await api.setCover(selected.id, image.id)
                          await loadMine()
                        })
                      }
                    >
                      ★
                    </button>
                  </div>
                ))}
              </div>
            </div>
            <div className="upload-card card">
              <h3>بارگذاری تصویر</h3>
              <label className="upload-drop">
                <b>تصویرهای تعمیرگاه را انتخاب کنید</b>
                <input
                  type="file"
                  accept="image/jpeg,image/png,image/webp"
                  multiple
                  onChange={(e) => void handleImages(e.target.files)}
                />
                <small>حداکثر ۱۰ تصویر، هر تصویر تا ۵ مگابایت؛ اولین تصویر کاور میشود.</small>
              </label>
            </div>
          </div>
        </section>

        <section className="section" id="schedule">
          <div className="section-head">
            <div>
              <h2>برنامهٔ کاری هفتگی</h2>
              <p>روز و ساعت فعالیت، بازه‌های چهار ساعته و ظرفیت هر بازه را تنظیم کنید.</p>
            </div>
            <span className="chip">{selected?.name ?? 'تعمیرگاهی انتخاب نشده'}</span>
          </div>
          <div className="card">
            <div className="days">
              {days.map((day, index) => (
                <div className="day-row" key={`${selectedId}-${day.weekday}`}>
                  <label className="day-name">
                    <input
                      type="checkbox"
                      checked={day.slots.length > 0}
                      onChange={(e) =>
                        setDays((current) =>
                          current.map((item, i) =>
                            i === index
                              ? {
                                  ...item,
                                  slots: e.target.checked
                                    ? [
                                        item.slots[0] ?? {
                                          id: 0,
                                          start_time: '08:00',
                                          end_time: '12:00',
                                          capacity: 3,
                                          is_active: true,
                                        },
                                      ]
                                    : [],
                                }
                              : item,
                          ),
                        )
                      }
                    />
                    {WEEKDAYS[day.weekday]}
                  </label>
                  <label className="control">
                    <input
                      type="time"
                      value={day.open_time}
                      onChange={(e) =>
                        setDays((current) =>
                          current.map((item, i) =>
                            i === index ? { ...item, open_time: e.target.value } : item,
                          ),
                        )
                      }
                    />
                  </label>
                  <label className="control">
                    <input
                      type="time"
                      value={day.close_time}
                      onChange={(e) =>
                        setDays((current) =>
                          current.map((item, i) =>
                            i === index ? { ...item, close_time: e.target.value } : item,
                          ),
                        )
                      }
                    />
                  </label>
                  <div className="day-slots">
                    {day.slots.map((slot, slotIndex) => (
                      <div className="slot-pill" key={slot.id || slotIndex}>
                        <input
                          type="time"
                          value={slot.start_time}
                          onChange={(e) =>
                            setDays((current) =>
                              current.map((item, i) =>
                                i === index
                                  ? {
                                      ...item,
                                      slots: item.slots.map((s, si) =>
                                        si === slotIndex
                                          ? {
                                              ...s,
                                              start_time: e.target.value,
                                              end_time: `${String((Number(e.target.value.split(':')[0]) + 4) % 24).padStart(2, '0')}:${e.target.value.split(':')[1]}`,
                                            }
                                          : s,
                                      ),
                                    }
                                  : item,
                              ),
                            )
                          }
                        />
                        <span>– {slot.end_time}</span>
                        <input
                          type="number"
                          min="1"
                          max="32767"
                          value={slot.capacity}
                          onChange={(e) =>
                            setDays((current) =>
                              current.map((item, i) =>
                                i === index
                                  ? {
                                      ...item,
                                      slots: item.slots.map((s, si) =>
                                        si === slotIndex
                                          ? {
                                              ...s,
                                              capacity: Number(e.target.value),
                                            }
                                          : s,
                                      ),
                                    }
                                  : item,
                              ),
                            )
                          }
                        />
                      </div>
                    ))}
                    {day.slots.length === 0 && <span className="help">روز کاری ثبت نشده</span>}
                    {day.slots.length > 0 &&
                      day.slots.length <
                        Math.floor(
                          (Number(day.close_time.split(':')[0]) * 60 +
                            Number(day.close_time.split(':')[1]) -
                            Number(day.open_time.split(':')[0]) * 60 -
                            Number(day.open_time.split(':')[1])) /
                            240,
                        ) && (
                        <button
                          className="quiet"
                          type="button"
                          onClick={() =>
                            setDays((current) =>
                              current.map((item, i) =>
                                i === index
                                  ? {
                                      ...item,
                                      slots: [
                                        ...item.slots,
                                        {
                                          id: 0,
                                          start_time:
                                            item.slots[item.slots.length - 1]?.end_time ??
                                            item.open_time,
                                          end_time: `${String((Number((item.slots[item.slots.length - 1]?.end_time ?? item.open_time).split(':')[0]) + 4) % 24).padStart(2, '0')}:00`,
                                          capacity: 3,
                                          is_active: true,
                                        },
                                      ],
                                    }
                                  : item,
                              ),
                            )
                          }
                        >
                          ＋ بازه
                        </button>
                      )}
                  </div>
                </div>
              ))}
            </div>
            <div className="schedule-foot">
              <small>هر بازهٔ نوبت باید ۴ ساعت باشد؛ ظرفیت عددی مثبت است.</small>
              <div className="card-actions">
                <button
                  className="quiet"
                  type="button"
                  disabled={missingWeekday < 0}
                  onClick={() => {
                    if (missingWeekday < 0) return
                    setDays((current) => normalizeWorkingDays([...current, emptyDay(missingWeekday)]))
                  }}
                >
                  {missingWeekday < 0 ? 'همهٔ روزها اضافه شده‌اند' : `افزودن ${WEEKDAYS[missingWeekday]}`}
                </button>
                <button className="primary" type="button" onClick={() => void saveSchedule()}>
                  ذخیرهٔ برنامه
                </button>
              </div>
            </div>
          </div>
        </section>

        <section className="section" id="slots">
          <div className="section-head">
            <div>
              <h2>ساخت نوبت‌های تقویمی</h2>
              <p>از برنامهٔ هفتگی تعمیرگاه، نوبت‌های تاریخ‌دار را برای یک بازه ایجاد کنید.</p>
            </div>
          </div>
          <div className="range-card card">
            <div className="control">
              <label htmlFor="slot-from">از تاریخ</label>
              <input
                id="slot-from"
                type="text"
                inputMode="numeric"
                dir="ltr"
                maxLength={10}
                placeholder="۱۴۰۵/۰۹/۱۶"
                value={fromDate}
                onChange={(e) => setFromDate(e.target.value)}
              />
            </div>
            <div className="control">
              <label htmlFor="slot-to">تا تاریخ</label>
              <input
                id="slot-to"
                type="text"
                inputMode="numeric"
                dir="ltr"
                maxLength={10}
                placeholder="۱۴۰۵/۰۹/۱۶"
                value={toDate}
                onChange={(e) => setToDate(e.target.value)}
              />
            </div>
            <button className="primary" type="button" onClick={() => void generate()}>
              ساخت نوبت‌ها
            </button>
            <div className="range-result">
              <strong>۰</strong>
              <span>پس از ساخت نوبت‌ها، تعداد آن‌ها در پیام نمایش داده می‌شود.</span>
            </div>
          </div>
        </section>

        <section className="section" id="holidays">
          <div className="section-head">
            <div>
              <h2>تعطیلات تعمیرگاه</h2>
              <p>تعطیلات را بخوانید، ثبت یا حذف کنید.</p>
            </div>
          </div>
          <div className="section-grid">
            <div className="form-grid card" style={{ alignContent: 'start' }}>
              <div className="field">
                <label htmlFor="holiday-from">از تاریخ (شمسی)</label>
                <input
                  id="holiday-from"
                  type="text"
                  inputMode="numeric"
                  dir="ltr"
                  placeholder="۱۴۰۴/۰۱/۰۱"
                  value={holidayFrom}
                  onChange={(e) => setHolidayFrom(e.target.value)}
                  aria-describedby="holiday-date-help"
                />
              </div>
              <div className="field">
                <label htmlFor="holiday-to">تا تاریخ (شمسی)</label>
                <input
                  id="holiday-to"
                  type="text"
                  inputMode="numeric"
                  dir="ltr"
                  placeholder="۱۴۰۴/۰۱/۰۱"
                  value={holidayTo}
                  onChange={(e) => setHolidayTo(e.target.value)}
                  aria-describedby="holiday-date-help"
                />
              </div>
              <small className="field full" id="holiday-date-help">تاریخ‌های بازه با قالب سال/ماه/روز شمسی وارد شوند.</small>
              <div className="field full">
                <label htmlFor="holiday-reason">علت یا توضیح</label>
                <input
                  id="holiday-reason"
                  maxLength={200}
                  value={holidayReason}
                  onChange={(e) => setHolidayReason(e.target.value)}
                />
              </div>
              <div className="field-actions">
                <button className="primary" type="button" onClick={() => void addHoliday()}>
                  ثبت تعطیلات
                </button>
              </div>
            </div>
            <div className="list-card card">
              <h3>تعطیلات ثبت‌شده</h3>
              <div className="holiday-list">
                {holidays.map((holiday) => (
                  <article className="holiday card" key={holiday.id}>
                    <div className="datebox">
                      <strong>{jalaliDay(holiday.holiday_date)}</strong>
                      <small>{formatDate(holiday.holiday_date)}</small>
                    </div>
                    <div>
                      <h4>تعطیلات تعمیرگاه</h4>
                      <p>{holiday.reason ?? 'بدون توضیح'}</p>
                    </div>
                    <button
                      type="button"
                      onClick={() =>
                        void run(async () => {
                          if (!selectedId) throw new Error('ابتدا تعمیرگاهی را انتخاب کنید.')
                          await api.deleteHoliday(selectedId, holiday.id)
                          setHolidays((current) => current.filter((row) => row.id !== holiday.id))
                        })
                      }
                    >
                      حذف
                    </button>
                  </article>
                ))}
                {holidays.length === 0 && <p className="api-note">تعطیلات ثبت‌شده‌ای وجود ندارد.</p>}
              </div>
            </div>
          </div>
        </section>

        <section className="section" id="directory">
          <div className="section-head">
            <div>
              <h2>فهرست عمومی تعمیرگاه‌ها</h2>
              <p>همهٔ کاربران تعمیرگاه‌های فعال را می‌بینند.</p>
            </div>
            <span className="chip">نمایش عمومی</span>
          </div>
          <div className="toolbar card">
            <div className="control searchbox">
              <label htmlFor="directory-q">نام تعمیرگاه</label>
              <input
                id="directory-q"
                type="search"
                value={directoryQuery}
                onChange={(e) => setDirectoryQuery(e.target.value)}
              />
            </div>
            <div className="control">
              <label htmlFor="directory-city">شهر</label>
              <SearchablePicker
                id="directory-city"
                label="شهر"
                options={cityOptions}
                value={directoryCity}
                onChange={(value) => setDirectoryCity(typeof value === 'string' ? value : '')}
                placeholder="جستجو یا انتخاب شهر"
                showAllOption={false}
              />
            </div>
            <div className="control">
              <label htmlFor="directory-specialty">تخصص</label>
              <SearchablePicker
                id="directory-specialty"
                label="تخصص"
                options={specialtyOptions}
                value={directorySpecialty}
                onChange={(value) => setDirectorySpecialty(typeof value === 'string' ? value : '')}
                placeholder="جستجو یا انتخاب تخصص"
                suggestFirst
                startsWithQuery
              />
            </div>
            <div className="control">
              <label htmlFor="directory-sort">مرتبسازی</label>
              <select
                id="directory-sort"
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value)}
              >
                <option value="id">شناسه</option>
                <option value="name">نام</option>
                <option value="city_id">شهر</option>
              </select>
            </div>
            <button className="secondary" type="button" onClick={() => void run(loadDirectory)}>
              اعمال فیلتر
            </button>
          </div>
          <div className="toolbar card">
            <div className="control">
              <label htmlFor="availability-from">نوبت از تاریخ</label>
              <input
                id="availability-from"
                type="text"
                inputMode="numeric"
                dir="ltr"
                maxLength={10}
                placeholder="۱۴۰۵/۰۹/۱۶"
                value={availabilityFrom}
                onChange={(e) => setAvailabilityFrom(e.target.value)}
              />
            </div>
            <div className="control">
              <label htmlFor="availability-to">تا تاریخ</label>
              <input
                id="availability-to"
                type="text"
                inputMode="numeric"
                dir="ltr"
                maxLength={10}
                placeholder="۱۴۰۵/۰۹/۱۶"
                value={availabilityTo}
                onChange={(e) => setAvailabilityTo(e.target.value)}
              />
            </div>
            <span className="help">برای هر تعمیرگاه، دکمهٔ بررسی زمان‌ها را بزنید.</span>
          </div>
          <div className="table-wrap card">
            <table className="table">
              <thead>
                <tr>
                  <th>تعمیرگاه</th>
                  <th>شهر و نشانی</th>
                  <th>مدیر</th>
                  <th>تخصص‌ها</th>
                  <th>نقشه</th>
                  <th>زمان‌ها</th>
                </tr>
              </thead>
              <tbody>
                {directory.map((shop) => (
                  <tr key={shop.id}>
                    <td>
                      <span className="status">
                        <i className="dot" />
                        فعال
                      </span>
                      <div className="workshop-name">{shop.name}</div>
                    </td>
                    <td>
                      {cities.find((city) => city.id === shop.city_id)?.name ?? shop.city_id} ·{' '}
                      {shop.address}
                    </td>
                    <td>
                      {shop.owner.first_name} {shop.owner.last_name}
                    </td>
                    <td>
                      {shop.specialty_ids.map((id) => (
                        <span className="chip" key={id}>
                          {specialties.find((specialty) => specialty.id === id)?.name ?? id}
                        </span>
                      ))}
                    </td>
                    <td>
                      <a className="secondary" href="#register" onClick={() => viewMap(shop)}>
                        نمایش
                      </a>
                    </td>
                    <td>
                      <button
                        className="quiet"
                        type="button"
                        onClick={() => void checkAvailability(shop.id)}
                      >
                        بررسی زمان‌ها
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {availabilityShopId && (
            <div className="availability">
              {availability.map((slot) => (
                <div
                  className={`availability-item ${slot.availability === 'FULL' ? 'full' : ''}`}
                  key={slot.slot_id}
                >
                  <small>{formatDate(slot.slot_date)}</small>
                  <strong>
                    {slot.start_time}–{slot.end_time}
                  </strong>
                  <span>{slot.availability === 'OPEN' ? 'ظرفیت دارد' : 'تکمیل ظرفیت'}</span>
                </div>
              ))}
              {availability.length === 0 && (
                <p className="api-note">نوبتی در بازهٔ انتخابشده یافت نشد.</p>
              )}
            </div>
          )}
        </section>

      </main>
      {message && <div className={`toast ${message.error ? 'error' : ''}`}>{message.text}</div>}
    </div>
  )
}

export default App
