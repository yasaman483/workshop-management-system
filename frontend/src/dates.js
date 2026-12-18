const persianMonths = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور', 'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند'];

const latinDigits = value => value
  .replace(/[۰-۹]/g, digit => String('۰۱۲۳۴۵۶۷۸۹'.indexOf(digit)))
  .replace(/[٠-٩]/g, digit => String('٠١٢٣٤٥٦٧٨٩'.indexOf(digit)));

function jalaliParts(gregorianDate) {
  const parts = new Intl.DateTimeFormat('en-US-u-ca-persian-nu-latn', {
    timeZone: 'UTC', year: 'numeric', month: 'numeric', day: 'numeric',
  }).formatToParts(new Date(`${gregorianDate}T00:00:00Z`));
  return Object.fromEntries(parts.map(part => [part.type, Number(part.value)]));
}

function jalaliToGregorian(year, month, day) {
  const jy = year + 1595;
  let days = -355668 + 365 * jy + Math.floor(jy / 33) * 8 + Math.floor(((jy % 33) + 3) / 4);
  days += day + (month < 7 ? (month - 1) * 31 : (month - 7) * 30 + 186);
  let gy = 400 * Math.floor(days / 146097);
  days %= 146097;
  if (days > 36524) {
    gy += 100 * Math.floor(--days / 36524);
    days %= 36524;
    if (days >= 365) days++;
  }
  gy += 4 * Math.floor(days / 1461);
  days %= 1461;
  if (days > 365) {
    gy += Math.floor((days - 1) / 365);
    days = (days - 1) % 365;
  }
  let gd = days + 1;
  const leap = gy % 4 === 0 && (gy % 100 !== 0 || gy % 400 === 0);
  const monthDays = [31, leap ? 29 : 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
  let gm = 0;
  while (gm < 12 && gd > monthDays[gm]) gd -= monthDays[gm++];
  return `${gy}-${String(gm + 1).padStart(2, '0')}-${String(gd).padStart(2, '0')}`;
}

export function jalaliInput(value) {
  const clean = latinDigits(value.trim()).replace(/[.-]/g, '/');
  if (/^\d{4}\/\d{1,2}\/\d{1,2}$/.test(clean)) return clean;
  const digits = clean.replace(/\D/g, '').slice(0, 8);
  return [digits.slice(0, 4), digits.slice(4, 6), digits.slice(6)].filter(Boolean).join('/');
}

export function parseJalaliDate(value) {
  const match = latinDigits(value.trim()).replace(/[.-]/g, '/').match(/^(\d{4})\/(\d{1,2})\/(\d{1,2})$/);
  if (!match) return '';
  const [, yearText, monthText, dayText] = match;
  const year = Number(yearText);
  const month = Number(monthText);
  const day = Number(dayText);
  if (year < 1000 || year > 9377 || month < 1 || month > 12 || day < 1 || day > (month <= 6 ? 31 : 30)) return '';
  const gregorian = jalaliToGregorian(year, month, day);
  const parts = jalaliParts(gregorian);
  return parts.year === year && parts.month === month && parts.day === day ? gregorian : '';
}

export function gregorianToday(date = new Date()) {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Tehran', year: 'numeric', month: '2-digit', day: '2-digit',
  }).formatToParts(date);
  const part = type => parts.find(item => item.type === type).value;
  return `${part('year')}-${part('month')}-${part('day')}`;
}

export function isFutureSlot(slot) {
  const now = new Date();
  const today = gregorianToday(now);
  if (slot.slot_date !== today) return slot.slot_date > today;
  const time = new Intl.DateTimeFormat('en-GB', {
    timeZone: 'Asia/Tehran', hour: '2-digit', minute: '2-digit', second: '2-digit', hourCycle: 'h23',
  }).format(now);
  return slot.start_time.slice(0, 8) > time;
}

export function addDateDays(value, days) {
  const [year, month, day] = value.split('-').map(Number);
  const date = new Date(Date.UTC(year, month - 1, day + days));
  return `${date.getUTCFullYear()}-${String(date.getUTCMonth() + 1).padStart(2, '0')}-${String(date.getUTCDate()).padStart(2, '0')}`;
}

export function formatJalaliDate(value) {
  const parts = jalaliParts(value);
  if (!parts.year || !parts.month || !parts.day) return value;
  const number = value => value.toLocaleString('fa-IR', { useGrouping: false });
  return `${number(parts.day)} ${persianMonths[parts.month - 1]} ${number(parts.year)}`;
}

export function formatJalaliInput(value) {
  const parts = jalaliParts(value);
  if (!parts.year || !parts.month || !parts.day) return '';
  const number = value => value.toLocaleString('fa-IR', { useGrouping: false });
  return `${number(parts.year)}/${number(parts.month).padStart(2, '۰')}/${number(parts.day).padStart(2, '۰')}`;
}
