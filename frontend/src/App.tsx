import { useCallback, useEffect, useMemo, useState, type MouseEvent } from 'react'
import Auth from './Auth.tsx'
import WorkshopMap from './WorkshopMap'
import {
  ApiError,
  api,
  rolePath,
  type AuthUser,
  type AvailabilitySlot,
  type City,
  type Holiday,
  type Specialty,
  type Workshop,
  type WorkingDay,
} from './api.ts'

const WEEKDAYS = ['شنبه', 'یکشنبه', 'دوشنبه', 'سهشنبه', 'چهارشنبه', 'پنجشنبه', 'جمعه']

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

function App({ embedded = false }: { embedded?: boolean }) {
  const [user, setUser] = useState<AuthUser | null>(null)
  const [accountOpen, setAccountOpen] = useState(false)
  const [routePath, setRoutePath] = useState(
    () => window.location.pathname.replace(/\/$/, '') || '/',
  )
  const [ready, setReady] = useState(false)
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
  const [holidayDate, setHolidayDate] = useState('')
  const [holidayReason, setHolidayReason] = useState('')
  const [availability, setAvailability] = useState<AvailabilitySlot[]>([])
  const [availabilityShopId, setAvailabilityShopId] = useState<number | null>(null)
  const [availabilityFrom, setAvailabilityFrom] = useState('')
  const [availabilityTo, setAvailabilityTo] = useState('')

  const selected = useMemo(
    () => mine.find((shop) => shop.id === selectedId) ?? null,
    [mine, selectedId],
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
    if (embedded) return
    const onPopState = () => setRoutePath(window.location.pathname.replace(/\/$/, '') || '/')
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [embedded])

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
        if (!embedded) {
          const target = rolePath(current.role)
          if (window.location.pathname.replace(/\/$/, '') !== target) {
            window.history.replaceState({}, '', target)
            setRoutePath(target)
          }
        }
        await Promise.all([loadReferences(), loadMine(), loadDirectory()])
      } catch {
        // A new session needs login; reference lists remain public.
        await run(loadReferences)
      } finally {
        setReady(true)
      }
    })()
  }, [embedded, loadDirectory, loadMine, loadReferences, run])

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
        setDays(schedule.days)
        setHolidays(holidayRows)
      } catch (error) {
        if (active) notify(error instanceof Error ? error.message : 'خطایی رخ داد.', true)
      }
    })()
    return () => {
      active = false
    }
  }, [selectedId, notify])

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
      setAccountOpen(false)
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
    window.history.replaceState({}, '', link.hash)
    target.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  function updateForm<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((current) => ({ ...current, [key]: value }))
  }

  async function saveWorkshop() {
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
    const activeDays = days.filter((day) => day.slots.length > 0)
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
      const payload = activeDays.map((day) => ({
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
      setDays(result.days)
      notify('برنامهٔ کاری ذخیره شد.')
    })
  }

  async function generate() {
    if (!selectedId || !fromDate || !toDate) return notify('تاریخ شروع و پایان را وارد کنید.', true)
    await run(async () => {
      const result = await api.generateSlots(selectedId, fromDate, toDate)
      notify(`${result.created_count} نوبت ایجاد شد.`)
    })
  }

  async function addHoliday() {
    if (!selectedId || !holidayDate) return notify('تاریخ تعطیلی را وارد کنید.', true)
    await run(async () => {
      const created = await api.createHoliday(selectedId, holidayDate, holidayReason)
      setHolidays((current) => [...current, created])
      setHolidayDate('')
      setHolidayReason('')
      notify('تعطیلی ثبت شد.')
    })
  }

  async function checkAvailability(shopId: number) {
    if (!availabilityFrom || !availabilityTo) return notify('بازهٔ تاریخ را مشخص کنید.', true)
    await run(async () => {
      setAvailabilityShopId(shopId)
      setAvailability(await api.availability(shopId, availabilityFrom, availabilityTo))
    })
  }

  const filteredMine = mine.filter((shop) => {
    const query = mineQuery.trim()
    return (!query || shop.name.includes(query)) && (!mineCity || String(shop.city_id) === mineCity)
  })

  if (!ready)
    return (
      <div className="app">
        <main>در حال بارگذاری…</main>
      </div>
    )

  if (!user && !preview) {
    if (embedded) return null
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
        <button className="top-icon" aria-label="اعلان‌ها">
          ♧
        </button>
        <button
          className="avatar"
          type="button"
          aria-label="حساب کاربری"
          aria-expanded={accountOpen}
          aria-controls="workshop-account-menu"
          onClick={() => setAccountOpen((open) => !open)}
        >
          {(user?.first_name ?? 'م').charAt(0)}
        </button>
        {accountOpen && (
          <div className="account-menu" id="workshop-account-menu" role="group" aria-label="حساب کاربری">
            <strong>{user ? `${user.first_name} ${user.last_name}` : 'حساب نمایشی'}</strong>
            {user && <button type="button" className="quiet" onClick={() => void handleLogout()}>خروج از حساب</button>}
          </div>
        )}
      </header>
      <aside className="sidebar" aria-label="منوی مدیریت تعمیرگاه">
        <div className="side-caption">مدیریت تعمیرگاه</div>
        <nav className="nav" onClick={navigateSection}>
          <a className="active" href="#dashboard">
            <b>▦</b>نمای کلی
          </a>
          <a href="#my-workshops">
            <b>⌂</b>تعمیرگاه‌های من
          </a>
          <a href="#register">
            <b>＋</b>ثبت تعمیرگاه
          </a>
          <a href="#schedule">
            <b>◷</b>برنامه کاری
          </a>
          <a href="#holidays">
            <b>▣</b>تعطیلات
          </a>
          <a href="#photos">
            <b>▧</b>تصاویر
          </a>
        </nav>
        <div className="side-caption">فهرست عمومی</div>
        <nav className="nav" onClick={navigateSection}>
          <a href="#directory">
            <b>⌕</b>همهٔ تعمیرگاه‌ها
          </a>
          <a href="#cities">
            <b>⌖</b>شهرها
          </a>
          <a href="#specialties">
            <b>✳</b>تخصص‌ها
          </a>
        </nav>
        <div className="account">
          <span className="avatar">{(user?.first_name ?? 'م').charAt(0)}</span>
          <strong>{user ? `${user.first_name} ${user.last_name}` : 'حساب نمایشی'}</strong>
          <small>مدیریت چند شعبه</small>
          {user && (
            <button
              type="button"
              className="quiet"
              style={{ marginTop: 8, width: '100%' }}
              onClick={() => void handleLogout()}
            >
              خروج
            </button>
          )}
        </div>
      </aside>
      <main id="dashboard">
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
              <p>همهٔ تعمیرگاههایی که با حساب شما ثبت شدهاند.</p>
            </div>
            <a href="#register" className="secondary" onClick={startNewShop}>
              ＋ تعمیرگاه جدید
            </a>
          </div>
          <div className="toolbar card">
            <div className="control searchbox">
              <label htmlFor="mine-q">جستجو در تعمیرگاههای من</label>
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
              <select id="mine-city" value={mineCity} onChange={(e) => setMineCity(e.target.value)}>
                <option value="">همهٔ شهرها</option>
                {cities.map((city) => (
                  <option key={city.id} value={city.id}>
                    {city.name}
                  </option>
                ))}
              </select>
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
                  ? 'برای نمایش تعمیرگاهها وارد حساب مدیر شوید.'
                  : 'تعمیرگاهی یافت نشد. تعمیرگاه جدید ثبت کنید.'}
              </p>
            )}
          </div>
        </section>

        <section className="section" id="register">
          <div className="section-head">
            <div>
              <h2>ثبت یا ویرایش تعمیرگاه</h2>
              <p>هر بار یک تعمیرگاه را انتخاب یا ثبت کنید؛ اطلاعات شعبهها از هم جدا میماند.</p>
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
              <select
                id="shop-city"
                value={form.city_id}
                onChange={(e) => updateForm('city_id', e.target.value)}
                required
              >
                <option value="">انتخاب از فهرست شهرها</option>
                {cities.map((city) => (
                  <option key={city.id} value={city.id}>
                    {city.name}
                  </option>
                ))}
              </select>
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
              <small>اگر نقطهای انتخاب نشود، سرور مختصات را از نشانی پیدا میکند.</small>
            </div>
            <div className="field full" id="specialties">
              <span className="legend">تخصصها</span>
              <div className="specialty-select">
                {specialties.map((specialty) => (
                  <label className="checkline" key={specialty.id}>
                    <input
                      type="checkbox"
                      checked={form.specialty_ids.includes(specialty.id)}
                      onChange={(e) =>
                        updateForm(
                          'specialty_ids',
                          e.target.checked
                            ? [...form.specialty_ids, specialty.id]
                            : form.specialty_ids.filter((id) => id !== specialty.id),
                        )
                      }
                    />
                    {specialty.name}
                  </label>
                ))}
              </div>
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

        <section className="section" id="cities">
          <div className="section-head">
            <div>
              <h2>فهرست شهرها</h2>
              <p>دادهٔ مرجع شهرها برای ثبت تعمیرگاه و جستجوی عمومی.</p>
            </div>
            <span className="chip">فهرست سراسری API</span>
          </div>
          <div className="list-card card">
            <h3>انتخاب شهر</h3>
            <div className="cities-grid">
              {cities.map((city) => (
                <label className="city-item" key={city.id}>
                  <input
                    type="radio"
                    name="city"
                    checked={form.city_id === String(city.id)}
                    onChange={() => updateForm('city_id', String(city.id))}
                  />
                  {city.name}
                </label>
              ))}
            </div>
          </div>
        </section>

        <section className="section" id="specialties">
          <div className="section-head">
            <div>
              <h2>تخصصها</h2>
              <p>فهرست تخصصهای فعالی که سرور تأیید کرده است.</p>
            </div>
            <span className="chip">{specialties.length} تخصص</span>
          </div>
          <div className="list-card card">
            <div className="chips">
              {specialties.map((specialty) => (
                <span className="chip" key={specialty.id}>
                  {specialty.name}
                </span>
              ))}
            </div>
          </div>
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
              <p className="api-note">تصویرها از مسیر محتوای API نمایش داده میشوند.</p>
            </div>
          </div>
        </section>

        <section className="section" id="schedule">
          <div className="section-head">
            <div>
              <h2>برنامهٔ کاری هفتگی</h2>
              <p>روز و ساعت فعالیت، بازههای چهار ساعته و ظرفیت هر بازه را تنظیم کنید.</p>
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
                  onClick={() => setDays((current) => [...current, emptyDay(current.length)])}
                >
                  افزودن روز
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
              <h2>ساخت نوبتهای تقویمی</h2>
              <p>از برنامهٔ هفتگی تعمیرگاه، نوبتهای تاریخ دار را برای یک بازه ایجاد کنید.</p>
            </div>
          </div>
          <div className="range-card card">
            <div className="control">
              <label htmlFor="slot-from">از تاریخ</label>
              <input
                id="slot-from"
                type="date"
                value={fromDate}
                onChange={(e) => setFromDate(e.target.value)}
              />
            </div>
            <div className="control">
              <label htmlFor="slot-to">تا تاریخ</label>
              <input
                id="slot-to"
                type="date"
                value={toDate}
                onChange={(e) => setToDate(e.target.value)}
              />
            </div>
            <button className="primary" type="button" onClick={() => void generate()}>
              ساخت نوبتها
            </button>
            <div className="range-result">
              <strong>۰</strong>
              <span>پس از ساخت نوبتها، تعداد آنها در پیام نمایش داده میشود.</span>
            </div>
          </div>
        </section>

        <section className="section" id="holidays">
          <div className="section-head">
            <div>
              <h2>تعطیلات تعمیرگاه</h2>
              <p>تعطیلیها را بخوانید، ثبت کنید یا حذف کنید.</p>
            </div>
          </div>
          <div className="section-grid">
            <div className="form-grid card" style={{ alignContent: 'start' }}>
              <div className="field full">
                <label htmlFor="holiday-date">تاریخ تعطیلی</label>
                <input
                  id="holiday-date"
                  type="date"
                  value={holidayDate}
                  onChange={(e) => setHolidayDate(e.target.value)}
                />
              </div>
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
                  ثبت تعطیلی
                </button>
              </div>
            </div>
            <div className="list-card card">
              <h3>تعطیلات ثبتشده</h3>
              <div className="holiday-list">
                {holidays.map((holiday) => (
                  <article className="holiday card" key={holiday.id}>
                    <div className="datebox">
                      <strong>{new Date(`${holiday.holiday_date}T00:00:00`).getDate()}</strong>
                      <small>{formatDate(holiday.holiday_date)}</small>
                    </div>
                    <div>
                      <h4>تعطیلی تعمیرگاه</h4>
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
                {holidays.length === 0 && <p className="api-note">تعطیلی ثبتشده وجود ندارد.</p>}
              </div>
            </div>
          </div>
        </section>

        <section className="section" id="directory">
          <div className="section-head">
            <div>
              <h2>فهرست عمومی تعمیرگاهها</h2>
              <p>همهٔ کاربران تعمیرگاههای فعال را میبینند.</p>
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
              <select
                id="directory-city"
                value={directoryCity}
                onChange={(e) => setDirectoryCity(e.target.value)}
              >
                <option value="">همهٔ شهرها</option>
                {cities.map((city) => (
                  <option key={city.id} value={city.id}>
                    {city.name}
                  </option>
                ))}
              </select>
            </div>
            <div className="control">
              <label htmlFor="directory-specialty">تخصص</label>
              <select
                id="directory-specialty"
                value={directorySpecialty}
                onChange={(e) => setDirectorySpecialty(e.target.value)}
              >
                <option value="">همهٔ تخصصها</option>
                {specialties.map((specialty) => (
                  <option key={specialty.id} value={specialty.id}>
                    {specialty.name}
                  </option>
                ))}
              </select>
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
                type="date"
                value={availabilityFrom}
                onChange={(e) => setAvailabilityFrom(e.target.value)}
              />
            </div>
            <div className="control">
              <label htmlFor="availability-to">تا تاریخ</label>
              <input
                id="availability-to"
                type="date"
                value={availabilityTo}
                onChange={(e) => setAvailabilityTo(e.target.value)}
              />
            </div>
            <span className="help">برای هر تعمیرگاه، دکمهٔ بررسی زمانها را بزنید.</span>
          </div>
          <div className="table-wrap card">
            <table className="table">
              <thead>
                <tr>
                  <th>تعمیرگاه</th>
                  <th>شهر و نشانی</th>
                  <th>مدیر</th>
                  <th>تخصصها</th>
                  <th>نقشه</th>
                  <th>زمانها</th>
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
                        بررسی زمانها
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

        <p className="footer-note">
          رابط کاربری مطابق طراحی ثبتشده و متصل به قرارداد workshops-management-api.
        </p>
      </main>
      {message && <div className={`toast ${message.error ? 'error' : ''}`}>{message.text}</div>}
    </div>
  )
}

export default App
