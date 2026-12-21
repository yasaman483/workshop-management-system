import { workshopApi, type Workshop } from '../workshopApi'

interface Props {
  selected: Workshop
  loadMine: () => Promise<void>
  run: (action: () => Promise<void>) => Promise<void>
  notify: (text: string, error?: boolean) => void
}

export default function WorkshopPhotos({ selected, loadMine, run, notify }: Props) {
  async function handleImages(files: FileList | null) {
    if (!files?.length) {
      notify('ابتدا تعمیرگاه را ذخیره و انتخاب کنید.', true)
      return
    }
    await run(async () => {
      for (const file of Array.from(files)) await workshopApi.uploadImage(selected.id, file)
      await loadMine()
      notify('تصاویر بارگذاری شدند.')
    })
  }

  const cover = selected.images.find(image => image.is_cover)
  return (
    <section className="section" id="photos">
      <div className="section-head">
        <div>
          <h2>تصاویر تعمیرگاه</h2>
          <p>
            تصاویر به تعمیرگاه انتخاب‌شده تعلق دارند و مدیر میتواند کاور را تعیین یا حذف کند.
          </p>
        </div>
        <span className="chip">{selected.name}</span>
      </div>
      <div className="photo-layout">
        <div className="list-card card">
          <h3>کاور تعمیرگاه</h3>
          <div className="photo-hero">
            {cover ? (
              <img
                src={cover.url}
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
            {selected.images.map((image) => (
              <div className="photo-thumb" key={image.id}>
                <img src={image.url} alt="" />
                {image.is_cover && <span className="cover-label">کاور</span>}
                <button
                  type="button"
                  aria-label="حذف تصویر"
                  onClick={() =>
                    void run(async () => {
                      await workshopApi.deleteImage(selected.id, image.id)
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
                      await workshopApi.setCover(selected.id, image.id)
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
  )
}
