import { useState } from 'react'
import { workshopApi, type Holiday } from '../workshopApi'
import { addDateDays, jalaliInput, parseJalaliDate } from '../dates.js'

interface Props {
  shopId: number
  visible: boolean
  holidays: Holiday[]
  onChange: (update: (rows: Holiday[]) => Holiday[]) => void
  notify: (message: string, error?: boolean) => void
}

function jalaliDay(value: string) {
  const parts = new Intl.DateTimeFormat('en-u-ca-persian-nu-latn', {
    timeZone: 'UTC', year: 'numeric', month: 'numeric', day: 'numeric',
  }).formatToParts(new Date(`${value}T00:00:00Z`))
  return parts.find((part) => part.type === 'day')?.value ?? ''
}

export default function WorkshopHolidays({ shopId, visible, holidays, onChange, notify }: Props) {
  const [holidayFrom, setHolidayFrom] = useState('')
  const [holidayTo, setHolidayTo] = useState('')
  const [holidayReason, setHolidayReason] = useState('')
  const [saving, setSaving] = useState(false)

  async function addHoliday() {
    const from = parseJalaliDate(holidayFrom)
    const to = parseJalaliDate(holidayTo)
    if (!from || !to) return notify('تاریخ شروع و پایان را به شمسی و با قالب ۱۴۰۴/۰۱/۰۱ وارد کنید.', true)
    if (to < from) return notify('تاریخ پایان باید بعد از تاریخ شروع باشد.', true)
    setSaving(true)
    try {
      let count = 0
      for (let date = from; date <= to; date = addDateDays(date, 1)) {
        const created = await workshopApi.createHoliday(shopId, date, holidayReason)
        onChange(rows => [...rows, created].sort((a, b) => a.holiday_date.localeCompare(b.holiday_date)))
        count++
      }
      setHolidayFrom('')
      setHolidayTo('')
      setHolidayReason('')
      notify(`${count} روز از تعطیلات ثبت شد.`)
    } catch (error) {
      notify(error instanceof Error ? error.message : 'ثبت تعطیلات انجام نشد.', true)
    } finally {
      setSaving(false)
    }
  }

  async function removeHoliday(id: number) {
    setSaving(true)
    try {
      await workshopApi.deleteHoliday(shopId, id)
      onChange(rows => rows.filter(row => row.id !== id))
    } catch (error) {
      notify(error instanceof Error ? error.message : 'حذف تعطیلات انجام نشد.', true)
    } finally {
      setSaving(false)
    }
  }

  if (!visible) return null
  return (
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
              onChange={(e) => setHolidayFrom(jalaliInput(e.target.value))}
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
              onChange={(e) => setHolidayTo(jalaliInput(e.target.value))}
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
            <button className="primary" type="button" disabled={saving} onClick={() => void addHoliday()}>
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
                  <small>{new Date(holiday.holiday_date + 'T00:00:00').toLocaleDateString('fa-IR', { dateStyle: 'medium' })}</small>
                </div>
                <div>
                  <h4>تعطیلات تعمیرگاه</h4>
                  <p>{holiday.reason ?? 'بدون توضیح'}</p>
                </div>
                <button
                  type="button"
                  disabled={saving}
                  onClick={() => void removeHoliday(holiday.id)}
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
  )
}
