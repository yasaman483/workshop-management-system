import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import Auth from './Auth.tsx'
import { api, rolePath } from './api.js'
import WorkshopMap from './WorkshopMap'
import {
  workshopApi,
  type AuthUser,
  type AvailabilitySlot,
  type City,
  type Holiday,
  type Specialty,
  type Workshop,
  type WorkingDay,
  type ScheduleDayInput,
} from './workshopApi'
import { jalaliInput, parseJalaliDate } from './dates.js'
import { AccountPanel } from './panels.jsx'
import { Modal } from './components.jsx'
import { useSession } from './session.jsx'
import Notifications, { NotificationBell, useNotifications } from './notifications.jsx'
import WorkshopReviews from './reviews.jsx'
import ManagerBookings from './ManagerBookings.jsx'
import { DatedSlots, WeeklySchedule, WEEKDAYS } from './ManagerSchedule.jsx'
import NavIcon from './manager/NavIcon'
import SearchablePicker from './manager/SearchablePicker'
import WorkshopHolidays from './manager/WorkshopHolidays'
import WorkshopForm from './manager/WorkshopForm'
import WorkshopSpecialties from './manager/WorkshopSpecialties'
import WorkshopPhotos from './manager/WorkshopPhotos'
import './App.css'

const sections = [
  ['dashboard', 'grid', 'نمای کلی'],
  ['my-workshops', 'store', 'تعمیرگاه‌های من'],
  ['appointments', 'calendar', 'نوبت‌ها'],
  ['schedule', 'calendar', 'برنامهٔ کاری'],
  ['holidays', 'holidays', 'تعطیلات'],
  ['reviews', 'star', 'نظرات'],
  ['photos', 'image', 'تصاویر'],
  ['specialties', 'wrench', 'تخصص‌ها'],
  ['register', 'plus', 'ثبت تعمیرگاه'],
  ['directory', 'search', 'همهٔ تعمیرگاه‌ها'],
]

function currentSection() {
  const name = window.location.hash.slice(1)
  if (name === 'slots') return 'schedule'
  return sections.some(([id]) => id === name) || name === 'edit' ? name : 'dashboard'
}

function normalizeWorkingDays(rows: WorkingDay[]): WorkingDay[] {
  const unique = new Map<number, WorkingDay>()
  for (const day of rows) {
    if (day.weekday >= 0 && day.weekday < WEEKDAYS.length && !unique.has(day.weekday)) {
      unique.set(day.weekday, {
        weekday: day.weekday,
        open_time: day.open_time.slice(0, 5),
        close_time: day.close_time.slice(0, 5),
        slots: day.slots.filter(slot => slot.is_active !== false).map(slot => ({
          ...slot, start_time: slot.start_time.slice(0, 5), end_time: slot.end_time.slice(0, 5),
        })),
      })
    }
  }
  return [...unique.values()].sort((a, b) => a.weekday - b.weekday)
}

function formatDate(value: string) {
  return new Intl.DateTimeFormat('fa-IR', { dateStyle: 'medium' }).format(
    new Date(`${value}T00:00:00`),
  )
}

function App({ embedded = false }: { embedded?: boolean }) {
  const session = useSession()
  const [standaloneUser, setUser] = useState<AuthUser | null>(null)
  const user = embedded ? session.user : standaloneUser
  const notifications = useNotifications(Boolean(user))
  const [routePath, setRoutePath] = useState(
    () => window.location.pathname.replace(/\/$/, '') || '/',
  )
  const [ready, setReady] = useState(false)
  const [openPopover, setOpenPopover] = useState<'notifications' | 'profile' | null>(null)
  const [activeSection, setActiveSection] = useState(currentSection)
  const preview = new URLSearchParams(window.location.search).has('preview')
  const [message, setMessage] = useState<{
    text: string
    error: boolean
  } | null>(null)

  const [cities, setCities] = useState<City[]>([])
  const [specialties, setSpecialties] = useState<Specialty[]>([])
  const [mine, setMine] = useState<Workshop[]>([])
  const [directory, setDirectory] = useState<Workshop[]>([])
  const directoryRequest = useRef(0)
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const currentShop = useRef(selectedId)
  currentShop.current = selectedId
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
  const [availability, setAvailability] = useState<AvailabilitySlot[]>([])
  const [availabilityShopId, setAvailabilityShopId] = useState<number | null>(null)
  const [availabilityFrom, setAvailabilityFrom] = useState('')
  const [availabilityTo, setAvailabilityTo] = useState('')
  const [scheduleError, setScheduleError] = useState('')
  const [scheduleAttempt, setScheduleAttempt] = useState(0)
  const [scheduleShopId, setScheduleShopId] = useState<number | null>(null)
  const [generated, setGenerated] = useState<{ date: string; count: number; revision: number } | null>(null)
  const [generating, setGenerating] = useState(false)
  const [mapShop, setMapShop] = useState<Workshop | null>(null)
  const mainRef = useRef<HTMLElement>(null)
  const needsShop = !['dashboard', 'my-workshops', 'register', 'directory'].includes(activeSection)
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
          error instanceof Error ? error.message : 'خطایی رخ داد.',
          true,
        )
      }
    },
    [notify],
  )

  const loadReferences = useCallback(async () => {
    const [cityRows, specialtyRows] = await Promise.all([workshopApi.cities(), workshopApi.specialties()])
    setCities(cityRows)
    setSpecialties(specialtyRows)
  }, [])

  const loadMine = useCallback(async () => {
    const rows = await workshopApi.mine()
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
    const request = ++directoryRequest.current
    const results = await workshopApi.list(params)
    if (request === directoryRequest.current) setDirectory(results)
  }, [directoryQuery, directoryCity, directorySpecialty, sortBy])

  useEffect(() => {
    const onPopState = () => setRoutePath(window.location.pathname.replace(/\/$/, '') || '/')
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])

  useEffect(() => {
    const navigateToHash = () => setActiveSection(currentSection())
    window.addEventListener('hashchange', navigateToHash)
    return () => window.removeEventListener('hashchange', navigateToHash)
  }, [])

  useEffect(() => {
    setOpenPopover(null)
    window.scrollTo(0, 0)
    mainRef.current?.scrollTo(0, 0)
  }, [activeSection])

  useEffect(() => {
    if (activeSection === 'schedule' && selectedId !== null && window.location.hash === '#slots') {
      document.getElementById('slots')?.scrollIntoView()
    }
  }, [activeSection, selectedId, scheduleShopId, scheduleError])

  useEffect(() => {
    if (activeSection !== 'directory') return
    const delay = window.setTimeout(() => void run(loadDirectory), 250)
    return () => window.clearTimeout(delay)
  }, [activeSection, loadDirectory, run])

  const navigate = useCallback((next: string) => {
    window.history.pushState({}, '', next)
    setRoutePath(next)
  }, [])

  useEffect(() => {
    if (embedded) {
      void Promise.all([run(loadReferences), run(loadMine)]).finally(() => setReady(true))
      return
    }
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
        await Promise.all([loadReferences(), loadMine()])
      } catch {
        // A new session needs login; reference lists remain public.
        await run(loadReferences)
      } finally {
        setReady(true)
      }
    })()
  }, [embedded, loadMine, loadReferences, run])

  useEffect(() => {
    setDays([])
    setHolidays([])
    setScheduleError('')
    setScheduleShopId(null)
    setGenerated(null)
    setFromDate('')
    setToDate('')
    if (!selectedId) return
    let active = true
    workshopApi.schedule(selectedId).then(schedule => {
      if (!active) return
      setDays(normalizeWorkingDays(schedule.days))
      setScheduleShopId(selectedId)
    }).catch(error => { if (active) setScheduleError(error.message) })
    workshopApi.holidays(selectedId).then(rows => {
      if (active) setHolidays(rows)
    }).catch(error => { if (active) notify(error.message, true) })
    return () => { active = false }
  }, [selectedId, notify, scheduleAttempt])

  function chooseShop(shop: Workshop, section: string) {
    setSelectedId(shop.id)
    window.location.hash = section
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

  function handleWorkshopSaved(saved: Workshop) {
    const creating = activeSection === 'register'
    setMine(rows => creating ? [...rows, saved] : rows.map(row => row.id === saved.id ? saved : row))
    if (currentShop.current !== selectedId || currentSection() !== activeSection) return
    setSelectedId(saved.id)
    window.location.hash = 'edit'
    notify(creating ? 'تعمیرگاه ثبت شد.' : 'تعمیرگاه به‌روز شد.')
  }

  async function saveSchedule(draft: ScheduleDayInput[]) {
    if (!selectedId || selectedId !== scheduleShopId) return
    const payload = draft.map(({ weekday, open_time, close_time, slots }) => ({
      weekday, open_time, close_time,
      slots: slots.map(({ start_time, end_time, capacity }) => ({ start_time, end_time, capacity })),
    }))
    const result = await workshopApi.saveSchedule(selectedId, payload)
    if (currentShop.current !== selectedId) return
    setDays(normalizeWorkingDays(result.days))
    notify('برنامهٔ کاری ذخیره شد.')
  }

  async function generate() {
    const from = parseJalaliDate(fromDate)
    const to = parseJalaliDate(toDate)
    if (!selectedId || !from || !to) return notify('تاریخ شروع و پایان را به شمسی و با قالب ۱۴۰۵/۰۹/۱۶ وارد کنید.', true)
    if (to < from) return notify('تاریخ پایان باید بعد از تاریخ شروع باشد.', true)
    if (generating) return
    setGenerating(true)
    await run(async () => {
      const result = await workshopApi.generateSlots(selectedId, from, to)
      if (currentShop.current !== selectedId) return
      setGenerated(previous => ({ date: from, count: result.created_count, revision: (previous?.revision || 0) + 1 }))
      notify(`${result.created_count} نوبت ایجاد شد.`)
    })
    setGenerating(false)
  }

  async function checkAvailability(shopId: number) {
    const from = parseJalaliDate(availabilityFrom)
    const to = parseJalaliDate(availabilityTo)
    if (!from || !to) return notify('بازهٔ تاریخ را به شمسی و با قالب ۱۴۰۵/۰۹/۱۶ وارد کنید.', true)
    if (to < from) return notify('تاریخ پایان باید بعد از تاریخ شروع باشد.', true)
    await run(async () => {
      setAvailabilityShopId(shopId)
      setAvailability(await workshopApi.availability(shopId, from, to))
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
          <img src="/images/wrench-logo.webp" alt="" />
          مکامن
        </a>
        <div className="dashboard-heading"><strong>به مکامن خوش آمدید</strong></div>
        <div className="search">
          <span aria-hidden="true">⌕</span>
          <input
            type="search"
            onKeyDown={event => { if (event.key === 'Enter') window.location.hash = 'directory' }}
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
            aria-label={notifications.unreadCount ? 'اعلان‌های خوانده‌نشده ' + notifications.unreadCount : 'اعلان‌ها'}
            aria-expanded={openPopover === 'notifications'}
            onClick={() => setOpenPopover('notifications')}
          >
            <NotificationBell unreadCount={notifications.unreadCount} />
          </button>
        </div>
        <div className="topbar-popover">
          <button
            className="top-icon profile-icon"
            type="button"
            aria-label="حساب کاربری"
            aria-expanded={openPopover === 'profile'}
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
        <Modal title={openPopover === 'profile' ? 'پروفایل' : 'اعلان‌ها'} onClose={() => setOpenPopover(null)}>
          {openPopover === 'notifications' ? <Notifications source={notifications} /> : embedded ? <AccountPanel /> : (
            <div className="form-stack">
              <strong>{user?.first_name} {user?.last_name}</strong>
              <p>{user?.phone}</p>
              <button className="primary" onClick={handleLogout}>خروج از حساب</button>
            </div>
          )}
        </Modal>
      )}
      {mapShop && <Modal title={mapShop.name} onClose={() => setMapShop(null)}>
        <WorkshopMap position={[mapShop.latitude, mapShop.longitude]} readOnly onPick={() => {}} />
      </Modal>}
      <aside className="sidebar" aria-label="منوی مدیریت تعمیرگاه">
        <div className="side-caption">مدیریت تعمیرگاه</div>
        <nav className="nav">
          {sections.map(([id, icon, title]) => {
            const active = id === activeSection || (activeSection === 'edit' && id === 'my-workshops')
            return <a key={id} href={'#' + id} className={active ? 'active' : ''} aria-current={active ? 'location' : undefined}>
              <b><NavIcon name={icon} /></b>{title}
            </a>
          })}
        </nav>
        <div className="account">
          <span className="account-avatar"><NavIcon name="user" /></span>
          <strong>{user ? `${user.first_name} ${user.last_name}` : 'حساب نمایشی'}</strong>
          <button type="button" className="account-profile-link" onClick={() => setOpenPopover('profile')}>مشاهده حساب کاربری</button>
        </div>
      </aside>
      <main id="dashboard" ref={mainRef}>
        <select className="manager-section-picker" aria-label="بخش مدیریت" value={activeSection}
          onChange={event => { window.location.hash = event.target.value }}>
          {activeSection === 'edit' && <option value="edit">ویرایش اطلاعات</option>}
          {sections.map(([id, , title]) => <option key={id} value={id}>{title}</option>)}
        </select>
        {needsShop && (mine.length ? (
          <label className="shop-switch">تعمیرگاه
            <select value={selectedId ?? ''} onChange={event => setSelectedId(Number(event.target.value))}>
              {mine.map(shop => <option key={shop.id} value={shop.id}>{shop.name}</option>)}
            </select>
          </label>
        ) : <p className="api-note">ابتدا <a href="#register">تعمیرگاه خود را ثبت کنید</a>.</p>)}
        {activeSection === 'dashboard' && <>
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
              <a href="#register" className="primary">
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
                تعمیرگاهی ذخیره می‌شود که انتخاب کرده‌اید.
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

          <nav className="manager-shortcuts" aria-label="دسترسی سریع">
            {sections.slice(1).map(([id, icon, title]) => <a key={id} href={'#' + id} className="card">
              <NavIcon name={icon} />{title}
            </a>)}
          </nav>
        </>}
        {activeSection === 'my-workshops' && (
          <section className="section" id="my-workshops">
            <div className="section-head">
              <div>
                <h2>تعمیرگاه‌های من</h2>
                <p>همهٔ تعمیرگاه‌هایی که با حساب شما ثبت شده‌اند.</p>
              </div>
              <a href="#register" className="secondary">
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
                      <button className="secondary" onClick={() => chooseShop(shop, 'edit')}>
                        ویرایش اطلاعات
                      </button>
                      <button className="primary" onClick={() => chooseShop(shop, 'schedule')}>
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
        )}

        {activeSection === 'appointments' && selectedId !== null && (
          <section className="section" id="appointments">
            <ManagerBookings key={selectedId} shopId={selectedId} />
          </section>
        )}

        {activeSection === 'reviews' && selectedId !== null && (
          <section className="section" id="reviews">
            <h2>نظرات مالکان خودرو</h2>
            <WorkshopReviews key={selectedId} workshopId={selectedId} />
          </section>
        )}

        {(activeSection === 'register' || (activeSection === 'edit' && selected)) && (
          <WorkshopForm key={`form-${activeSection === 'register' ? 'new' : selectedId}`}
            shop={activeSection === 'register' ? null : selected}
            cityOptions={cityOptions} specialtyOptions={specialtyOptions} notify={notify}
            onSaved={handleWorkshopSaved} />
        )}

        {activeSection === 'photos' && selected && (
          <WorkshopPhotos selected={selected} loadMine={loadMine} run={run} notify={notify} />
        )}

        {activeSection === 'specialties' && selected && (
          <WorkshopSpecialties key={`specialties-${selected.id}`} shop={selected} specialtyOptions={specialtyOptions}
            run={run} loadMine={loadMine} />
        )}

        {activeSection === 'schedule' && selectedId !== null && (<>
          <section className="section" id="schedule">
            <div className="section-head">
              <a className="quiet" href="#slots">رفتن به بازه‌های تقویمی</a>
            </div>
            {scheduleError ? <div className="vehicle-error">
              <p role="alert" className="error">{scheduleError}</p>
              <button className="secondary" onClick={() => setScheduleAttempt(n => n + 1)}>تلاش دوباره</button>
            </div> : scheduleShopId === selectedId
              ? <WeeklySchedule key={selectedId} days={days} onSave={saveSchedule} />
              : <p className="api-note">در انتظار دریافت برنامهٔ تعمیرگاه…</p>}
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
                  onChange={(e) => setFromDate(jalaliInput(e.target.value))}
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
                  onChange={(e) => setToDate(jalaliInput(e.target.value))}
                />
              </div>
              <button className="primary" type="button" disabled={generating} onClick={() => void generate()}>
                ساخت نوبت‌ها
              </button>
              {generated && <div className="range-result"><strong>{generated.count}</strong> نوبت جدید</div>}
            </div>
            <DatedSlots key={String(selectedId) + ':' + (generated?.revision ?? 0)}
              shopId={selectedId} initialDate={generated?.date} />
          </section>
        </>)}

        {selectedId !== null && (
          <WorkshopHolidays key={`holidays-${selectedId}`} shopId={selectedId} visible={activeSection === 'holidays'}
            holidays={holidays} notify={notify} onChange={update => {
              if (currentShop.current === selectedId) setHolidays(update)
            }} />
        )}

        {activeSection === 'directory' && (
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
                  onChange={(e) => setAvailabilityFrom(jalaliInput(e.target.value))}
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
                  onChange={(e) => setAvailabilityTo(jalaliInput(e.target.value))}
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
                        <button className="secondary" onClick={() => setMapShop(shop)}>نمایش</button>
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
                  <p className="api-note">نوبتی در بازهٔ انتخاب‌شده یافت نشد.</p>
                )}
              </div>
            )}
          </section>
        )}

      </main>
      {message && <div className={`toast ${message.error ? 'error' : ''}`}>{message.text}</div>}
    </div>
  )
}

export default App
