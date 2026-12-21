import { useState } from 'react'
import { workshopApi, type Workshop } from '../workshopApi'
import WorkshopMap from '../WorkshopMap'
import SearchablePicker, { type PickerOption } from './SearchablePicker'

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

interface Props {
  shop: Workshop | null
  cityOptions: PickerOption[]
  specialtyOptions: PickerOption[]
  onSaved: (shop: Workshop) => void
  notify: (message: string, error?: boolean) => void
}

export default function WorkshopForm({ shop, cityOptions, specialtyOptions, onSaved, notify }: Props) {
  const [form, setForm] = useState<FormState>(() => shop ? toForm(shop) : emptyForm)
  const [position, setPosition] = useState<[number, number] | null>(() => shop ? [shop.latitude, shop.longitude] : null)

  const [saving, setSaving] = useState(false)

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
    setSaving(true)
    try {
      const saved = shop ? await workshopApi.patch(shop.id, payload) : await workshopApi.create(payload)
      setForm(toForm(saved))
      setPosition([saved.latitude, saved.longitude])
      onSaved(saved)
    } catch (error) {
      notify(error instanceof Error ? error.message : 'ذخیرهٔ تعمیرگاه انجام نشد.', true)
    } finally {
      setSaving(false)
    }
  }

  return (
    <section className="section" id="register">
      <div className="section-head">
        <div>
          <h2>ثبت یا ویرایش تعمیرگاه</h2>
          <p>هر بار یک تعمیرگاه را انتخاب یا ثبت کنید؛ اطلاعات شعبه‌ها از هم جدا می‌ماند.</p>
        </div>
        <span className="chip">{shop ? `ویرایش: ${shop.name}` : 'فرم تعمیرگاه'}</span>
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
        <div className="field full">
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
          <button className="primary" type="submit" disabled={saving}>
            {shop ? 'ذخیرهٔ تغییرات' : 'ذخیرهٔ تعمیرگاه'}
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
  )
}
