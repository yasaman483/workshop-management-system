import { useState } from 'react';
import { Modal } from './components.jsx';
import SearchPicker from './SearchPicker.jsx';
import WorkshopBrowser, { useWorkshopFilters } from './WorkshopBrowser.jsx';
import './landing.css';

type BrowseMode = '' | 'all' | 'suggest' | 'services';
type FilterItem = { id: number; name: string };
type FilterProps = {
  icon: 'pin' | 'wrench';
  label: string;
  items: readonly FilterItem[];
  value: string;
  onChange: (value: string) => void;
};
type LandingProps = { navigate: (path: string) => void };

const links = [
  ['home', 'خانه'], ['services', 'خدمات'], ['steps', 'نحوهٔ کار'],
  ['features', 'امکانات'], ['owners', 'برای تعمیرگاه‌داران'],
];
const services = ['مکانیکی خودرو', 'تعمیر موتور', 'تعمیر گیربکس', 'سیستم ترمز', 'برق خودرو', 'کولر و بخاری', 'صافکاری و نقاشی', 'تعویض روغن و سرویس', 'میزان فرمان و بالانس', 'باتری\u200cسازی', 'لاستیک و پنچرگیری'];

function Filter({ icon, label, items, value, onChange }: FilterProps) {
  return <div className="field brand-picker">
    <svg className="i"><use href={'#' + icon} /></svg>
    <SearchPicker id={'landing-' + icon} label={label} placeholder={label}
      options={items.map(item => ({ value: String(item.id), label: item.name }))}
      value={value} onChange={onChange} />
  </div>;
}

export default function Landing({ navigate }: LandingProps) {
  const filters: ReturnType<typeof useWorkshopFilters> & { error?: boolean } = useWorkshopFilters();
  const specialties: readonly FilterItem[] = filters.specialties;
  const [menu, setMenu] = useState(false);
  const [browse, setBrowse] = useState<BrowseMode>('');
  const [query, setQuery] = useState('');

  function searchService(name: string) {
    const match = specialties.find(item => item.name === name);
    filters.setService(match ? String(match.id) : '');
    setQuery(match ? '' : name);
    setBrowse('all');
  }

  return <>
    <main className="landing" onKeyDown={event => { if (event.key === 'Escape') setMenu(false); }}>
      <svg width="0" height="0" style={{ position: 'absolute' }}><defs>
      <symbol id="pin" viewBox="0 0 24 24"><path d="M20 10c0 6-8 12-8 12S4 16 4 10a8 8 0 1 1 16 0"/><circle cx="12" cy="10" r="3"/></symbol>
      <symbol id="search" viewBox="0 0 24 24"><circle cx="10" cy="10" r="7"/><path d="m15 15 7 7"/></symbol>
      <symbol id="wrench" viewBox="0 0 24 24"><path d="M14 3a7 7 0 0 0-8 9L2 17a3 3 0 0 0 5 5l6-7a7 7 0 0 0 8-9l-5 4-3-3z"/></symbol>
      <symbol id="cal" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 2v6m10-6v6M3 11h18m-14 4h3m4 0h3m-10 3h3"/></symbol>
      <symbol id="calc" viewBox="0 0 24 24"><rect x="3" y="5" width="18" height="16" rx="2"/><path d="M7 2v6m10-6v6M3 11h18m-14 5 3 3 6-6"/></symbol>
      <symbol id="car" viewBox="0 0 24 24"><path d="m4 10 2-6h12l2 6m-17 0h18v8H3zm2 8v3h3v-3m8 0v3h3v-3M6 14h2m8 0h2M4 7h16"/></symbol>
      <symbol id="bell" viewBox="0 0 24 24"><path d="M5 16h14l-2-4V8a5 5 0 0 0-10 0v4zm5 4h4"/></symbol>
      <symbol id="doc" viewBox="0 0 24 24"><rect x="5" y="3" width="14" height="19" rx="2"/><path d="M9 3V1h6v2m-6 5h6m-6 4h6m-6 4h4"/></symbol>
      <symbol id="shield" viewBox="0 0 24 24"><path d="m12 2 8 3v6c0 5-4 8-8 11-4-3-8-6-8-11V5z"/><path d="m8 11 3 3 5-6"/></symbol>
      <symbol id="store" viewBox="0 0 24 24"><path d="M3 9h18l-2-6H5zm1 0v13h16V9m-12 13v-8h5v8"/></symbol>
      <symbol id="star" viewBox="0 0 24 24"><path d="m12 3 2.7 5.8 6.3.7-4.7 4.3 1.3 6.2L12 17l-5.6 3 1.3-6.2L3 9.5l6.3-.7z"/></symbol>
      <symbol id="ck" viewBox="0 0 24 24"><path d="m5 12 5 5 9-10"/></symbol>
      <symbol id="mn" viewBox="0 0 24 24"><path d="M4 7h16M4 12h16M4 17h16"/></symbol><symbol id="chev" viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></symbol>
      </defs></svg>

      <header id="home" className="hero">
       <div className="wrap">
        <nav className="topnav" aria-label="ناوبری اصلی">
          <a className="landing-brand" href="#home"><img src="/images/wrench-logo.webp" alt="" />مکامن</a>
          <ul>{links.map(([id, label]) => <li key={id}><a href={'#' + id}>{label}</a></li>)}</ul>
          <div className="auth-actions">
            <a className="btn" href="/login">ورود</a>
            <a className="btn p" href="/signup">ثبت‌نام</a>
            <button className="menu" aria-label="منو" aria-expanded={menu} onClick={() => setMenu(!menu)}><svg className="i"><use href="#mn"/></svg></button>
          </div>
          {menu && <div className="mobile-links" onClick={() => setMenu(false)}>
            {links.map(([id, label]) => <a key={id} href={'#' + id}>{label}</a>)}
            <a href="/login">ورود</a>
            <a href="/guest">ادامه به‌عنوان مهمان</a>
          </div>}
        </nav>
        <div>
         <span className="intro-tag"><b></b>نوبت‌دهی آنلاین تعمیرگاه‌های خودرو</span>
         <h1>بهترین خدمات را برای <em>خودروی خود</em> پیدا کنید.</h1>
         <p className="lead">تعمیرگاه‌های نزدیک را پیدا کنید، زمان‌های خالی را در تقویم شمسی ببینید و برای خودرویتان نوبت بگیرید.</p>
         <div className="search" id="find">
          <div className="row">
            <Filter icon="pin" label="انتخاب شهر" items={filters.cities} value={filters.city} onChange={filters.setCity} />
            <Filter icon="wrench" label="نوع خدمت" items={specialties} value={filters.service} onChange={filters.setService} />
          </div>
          {filters.error && <button className="retry" onClick={filters.retry}>دریافت دوبارهٔ فهرست شهرها و خدمات</button>}
          <div className="act">
            <button className="btn p" onClick={() => setBrowse('all')}><svg className="i"><use href="#search"/></svg>جست‌وجوی تعمیرگاه</button>
            <button className="btn" onClick={() => setBrowse('suggest')}>تعمیرگاه‌های پیشنهادی</button>
          </div>
         </div>
         <a className="guest-link" href="/guest">ادامه به‌عنوان مهمان <span aria-hidden="true">←</span></a>
        </div>
        <div className="photo" role="img" aria-label="تصویر نمونهٔ تعمیرکار، فاصله و زمان نوبت">
         <div className="img"></div>
         <div className="float f1"><div className="ic"><svg className="i"><use href="#calc"/></svg></div><div><small>اولین نوبت خالی</small><strong>امروز، ساعت ۱۶:۰۰</strong></div></div>
         <div className="float f2"><div className="ic"><svg className="i"><use href="#pin"/></svg></div><div><small>فاصله تا شما</small><strong>۲٫۴ کیلومتر</strong><div className="stars">★★★★★</div></div></div>
        </div>
       </div>
      </header>

      <section id="services"><div className="wrap">
       <div className="sh"><small>خدمات</small><h2>خدمات مورد نیاز خودروی شما</h2><p>از سرویس دوره‌ای تا صافکاری و نقاشی، تخصص مورد نیازتان را انتخاب کنید تا تعمیرگاه‌های مرتبط را ببینید.</p></div>
       <div className="chips">
         {services.map(name => <button className="chip" key={name} onClick={() => searchService(name)}>
          <svg className="i"><use href="#wrench"/></svg>{name}
         </button>)}
         <button className="chip more" onClick={() => setBrowse('services')}>
           {filters.disabled ? 'مشاهدهٔ تخصص‌ها' : `مشاهدهٔ همهٔ ${specialties.length.toLocaleString('fa-IR')} تخصص`}
         </button>
       </div>
      </div></section>

      <section id="steps"><div className="wrap">
       <div className="sh"><small>نحوهٔ کار</small><h2>در سه قدم نوبت بگیرید</h2><p>بدون نیاز به تماس تلفنی</p></div>
       <div className="steps">
        <div className="step"><div className="n">۱</div><h3>تعمیرگاه را پیدا کنید</h3><p>شهر و نوع خدمت را انتخاب کنید یا تعمیرگاه‌های پیشنهادی را ببینید.</p>
         <div className="mini"><div className="r"><span className="dot"><svg className="i" style={{ width: '18px', height: '18px' }}><use href="#store"/></svg></span><div><b>تعمیرگاه نمونه</b><div className="stars" style={{ fontSize: '12px' }}>★★★★☆</div></div></div></div></div>
        <div className="step"><div className="n">۲</div><h3>زمان نوبت را انتخاب کنید</h3><p>خودرویتان را انتخاب کنید و از میان زمان‌های آزاد در تقویم شمسی، زمان مناسب را برگزینید.</p>
         <div className="mini"><div className="t"><span>بازه‌های چهارساعته</span><span>آذر ۱۴۰۵</span></div><div className="slots"><div className="off">۰۸–۱۲</div><div className="on">۱۲–۱۶</div><div>۱۶–۲۰</div></div></div></div>
        <div className="step"><div className="n">۳</div><h3>نوبتتان را ثبت کنید</h3><p>پس از ثبت نوبت، جزئیات آن را در بخش «نوبت‌های من» ببینید و در زمان تعیین‌شده به تعمیرگاه بروید.</p>
         <div className="mini"><div className="r"><span className="dot"><svg className="i" style={{ width: '18px', height: '18px' }}><use href="#bell"/></svg></span><div><b>یادآور نوبت</b><div style={{ color: 'var(--mute)', fontSize: '12px' }}>فردا ساعت ۱۲ نوبت دارید.</div></div></div></div></div>
       </div>
      </div></section>

      <section id="features"><div className="wrap">
       <div className="sh"><small>امکانات</small><h2>مدیریت خودرو و نوبت‌ها در یک‌جا</h2></div>
       <div className="feat">
        <div className="feature-card"><div className="ic"><svg className="i"><use href="#cal"/></svg></div><h3>رزرو با تقویم شمسی</h3><p>زمان‌های آزاد هر تعمیرگاه را با توجه به روزهای کاری و تعطیلی آن ببینید.</p></div>
        <div className="feature-card"><div className="ic"><svg className="i"><use href="#pin"/></svg></div><h3>تعمیرگاه‌های نزدیک</h3><p>با اجازهٔ دسترسی به موقعیت مکانی، تعمیرگاه‌های نزدیک و اولین نوبت‌های آزاد آن‌ها را ببینید.</p></div>
        <div className="feature-card"><div className="ic"><svg className="i"><use href="#car"/></svg></div><h3>خودروهای من</h3><p>برند، مدل و پلاک خودروهایتان را یک‌بار ثبت کنید و برای نوبت‌های بعدی، خودروی مورد نظر را از فهرست انتخاب کنید.</p></div>
        <div className="feature-card"><div className="ic"><svg className="i"><use href="#bell"/></svg></div><h3>اعلان و پیامک یادآور</h3><p>اعلان‌های ثبت، تغییر و لغو نوبت را ببینید و پیش از موعد، یادآوری دریافت کنید.</p></div>
        <div className="feature-card"><div className="ic"><svg className="i"><use href="#star"/></svg></div><h3>نظر و امتیاز مشتریان</h3><p>برای انتخاب تعمیرگاه، نظر دیگران را بخوانید و پس از دریافت خدمات، به تعمیرگاه امتیاز بدهید.</p></div>
        <div className="feature-card"><div className="ic"><svg className="i"><use href="#doc"/></svg></div><h3>سوابق خدمات</h3><p>تاریخچهٔ نوبت‌ها و خدمات هر خودرو همیشه در دسترس شماست.</p></div>
       </div>
      </div></section>

      <div id="owners" className="mgr">
       <div style={{ position: 'relative', zIndex: '1' }}>
        <small>برای مدیران تعمیرگاه</small>
        <h2>تعمیرگاهتان را ثبت کنید و نوبت‌ها را آنلاین مدیریت کنید</h2>
        <p>برنامهٔ کاری، ظرفیت و نوبت‌های رزروشده را در پنل تعمیرگاه مدیریت کنید.</p>
        <ul>
         <li><i><svg className="i"><use href="#ck"/></svg></i>تعریف بازه‌های کاری چهارساعته و روزهای تعطیل</li>
         <li><i><svg className="i"><use href="#ck"/></svg></i>تعیین ظرفیت هر بازه و جلوگیری از رزرو بیش از ظرفیت</li>
         <li><i><svg className="i"><use href="#ck"/></svg></i>مدیریت رزروها، تخصص‌ها و عکس‌های تعمیرگاه</li>
         <li><i><svg className="i"><use href="#ck"/></svg></i>مشاهدهٔ نظرها و امتیازهای مشتریان</li>
        </ul>
        <a className="btn w lg" href="/signup">ثبت‌نام به‌عنوان مدیر تعمیرگاه</a>
       </div>
       <div className="dash" aria-label="نمونهٔ پنل مدیر تعمیرگاه">
        <div className="hd"><strong>پنل مدیر تعمیرگاه</strong><span>این هفته</span></div>
        <div className="kp"><div><small>نوبت‌های امروز</small><b>۸</b></div><div><small>ظرفیت آزاد</small><b>۴</b></div><div><small>امتیاز</small><b>۴٫۷</b></div></div>
        <div className="tbl">
         <div className="tr th"><span>مشتری</span><span>خدمت</span><span>بازه</span><span>وضعیت</span></div>
         <div className="tr"><span>علی رضایی</span><span>تعویض روغن</span><span>۰۸–۱۲</span><span><i className="pill g">تأییدشده</i></span></div>
         <div className="tr"><span>مریم احمدی</span><span>سیستم ترمز</span><span>۰۸–۱۲</span><span><i className="pill b">در حال انجام</i></span></div>
         <div className="tr"><span>محمد حسینی</span><span>برق خودرو</span><span>۱۲–۱۶</span><span><i className="pill y">در انتظار</i></span></div>
         <div className="tr"><span>زهرا موسوی</span><span>بالانس چرخ</span><span>۱۶–۲۰</span><span><i className="pill g">تأییدشده</i></span></div>
        </div>
       </div>
      </div>

      <div className="cta">
       <div><h2>برای شروع آماده‌اید؟</h2><p>برای رزرو نوبت و مدیریت خدمات خودرو وارد حساب خود شوید.</p></div>
       <div><a className="btn lg" href="/login">ورود</a><a className="btn p lg" href="/signup">ایجاد حساب کاربری</a></div>
      </div>

      <footer><div className="wrap">
       <div className="g">
        <div><div className="landing-brand"><img src="/images/wrench-logo.webp" alt="" />مکامن</div><p>سامانهٔ نوبت‌دهی و مدیریت تعمیرگاه‌های خودرو</p></div>
        <div><h4>دسترسی سریع</h4><ul><li><a href="#find">جست‌وجوی تعمیرگاه</a></li><li><button onClick={() => setBrowse('suggest')}>تعمیرگاه‌های پیشنهادی</button></li><li><a href="#find">رزرو نوبت</a></li></ul></div>
        <div><h4>حساب کاربری</h4><ul><li><a href="/login">ورود</a></li><li><a href="/signup">ثبت‌نام</a></li><li><a href="/customer">نوبت‌های من</a></li></ul></div>
        <div><h4>برای تعمیرگاه‌ها</h4><ul><li><a href="/signup">ثبت تعمیرگاه</a></li><li><a href="/manager#appointments">مدیریت نوبت‌ها</a></li><li><a href="/manager#schedule">برنامهٔ کاری</a></li></ul></div>
       </div>
       <div className="c">© مکامن — تمامی حقوق محفوظ است.</div>
      </div></footer>
    </main>
    {browse && <Modal title={browse === 'suggest' ? 'تعمیرگاه‌های پیشنهادی' : browse === 'services' ? 'انتخاب تخصص' : 'تعمیرگاه‌ها'}
      onClose={() => { setBrowse(''); setQuery(''); }}>
      {browse === 'services' ? <div className="panel-list">
        {filters.error ? <button className="secondary" onClick={filters.retry}>تلاش دوباره</button>
          : filters.disabled ? <p>در حال دریافت تخصص‌ها…</p>
          : specialties.length ? specialties.map(item =>
            <button key={item.id} className="secondary" onClick={() => searchService(item.name)}>{item.name}</button>)
          : <p>تخصصی ثبت نشده است.</p>}
      </div> : <WorkshopBrowser filters={filters} initialQuery={query} suggestions={browse === 'suggest'}
        onBook={() => navigate('/login')} />}
    </Modal>}
  </>;
}
