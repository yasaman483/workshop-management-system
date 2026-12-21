import { normalizeDigits } from './api.js';

// Matches vehicles-development / VehicleCreate and IRANIAN_PLATE_LETTERS.
export const plateLetters = ['الف', 'ب', 'پ', 'ت', 'ث', 'ج', 'چ', 'د', 'ز', 'س', 'ش', 'ص', 'ط', 'ع', 'ف', 'ق', 'ک', 'گ', 'ل', 'م', 'ن', 'و', 'ه', 'ی'];
export const vehicleTypes = { CAR: 'سواری', SUV: 'شاسی‌بلند', PICKUP: 'وانت', VAN: 'ون', MOTORCYCLE: 'موتورسیکلت', TRUCK: 'کامیون' };
export const emptyVehicle = { model_id: '', plate_left: '', plate_letter: '', plate_serial: '', plate_region: '' };

export function vehiclePayload(values) {
  return {
    model_id: Number(values.model_id),
    plate_left: normalizeDigits(values.plate_left.trim()),
    plate_letter: values.plate_letter,
    plate_serial: normalizeDigits(values.plate_serial.trim()),
    plate_region: normalizeDigits(values.plate_region.trim()),
  };
}

export function vehicleValidation(data) {
  if (!Number.isInteger(data.model_id) || data.model_id <= 0) return 'برند و مدل خودرو را انتخاب کنید.';
  if (!/^[0-9]{2}$/.test(data.plate_left)) return 'بخش اول پلاک باید دقیقاً ۲ رقم باشد.';
  if (!plateLetters.includes(data.plate_letter)) return 'حرف پلاک را انتخاب کنید.';
  if (!/^[0-9]{3}$/.test(data.plate_serial)) return 'بخش سه‌رقمی پلاک را کامل وارد کنید.';
  if (!/^[0-9]{2}$/.test(data.plate_region)) return 'کد ایران باید دقیقاً ۲ رقم باشد.';
  return '';
}

export const vehicleChanges = (data, original) => Object.fromEntries(
  Object.entries(data).filter(([key, value]) => value !== original[key]),
);

// Keep each numeric group separate from the Persian letter, even inside native options.
export function plateLabel(number = '') {
  const parts = number.match(/^(\d{2})([^\d]+)(\d{3})-(\d{2})$/u);
  if (!parts) return number;
  const [, left, letter, serial, region] = parts;
  return `\u2066${left} \u2067${letter}\u2069 ${serial} | \u2067ایران ${region}\u2069\u2069`;
}
