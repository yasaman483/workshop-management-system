import { useState } from 'react'
import { workshopApi, type Workshop } from '../workshopApi'
import SearchablePicker, { type PickerOption } from './SearchablePicker'

interface Props {
  shop: Workshop
  specialtyOptions: PickerOption[]
  run: (action: () => Promise<void>, success?: string) => Promise<void>
  loadMine: () => Promise<void>
}

export default function WorkshopSpecialties({ shop, specialtyOptions, run, loadMine }: Props) {
  const [ids, setIds] = useState(shop.specialty_ids)
  return (
    <section className="section" id="specialties">
      <h2>تخصص‌های تعمیرگاه</h2>
      <div className="card specialty-editor">
        <SearchablePicker id="specialty-editor" label="تخصص‌ها" options={specialtyOptions}
          value={ids.map(String)} multiple suggestFirst startsWithQuery
          placeholder="جستجو و انتخاب تخصص"
          onChange={value => setIds(Array.isArray(value) ? value.map(Number) : [])} />
        <button type="button" className="primary" onClick={() => void run(async () => {
          await workshopApi.patch(shop.id, { specialty_ids: ids })
          await loadMine()
        }, 'تخصص‌ها ذخیره شدند.')}>ذخیرهٔ تخصص‌ها</button>
      </div>
    </section>
  )
}
