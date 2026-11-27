export function fourHourSlot(start) {
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(start || '')) return null;
  const [hours, minutes] = start.split(':').map(Number);
  const end = hours * 60 + minutes + 240;
  if (end > 24 * 60) return null;
  return {
    start,
    end: `${String(Math.floor(end / 60)).padStart(2, '0')}:${String(end % 60).padStart(2, '0')}`,
  };
}

export function scheduleError(days, slots) {
  if (!days.length) return 'حداقل یک روز کاری انتخاب کنید.';
  if (!slots.length) return 'حداقل یک بازهٔ ۴ ساعته تعریف کنید.';
  if (slots.some(slot => !fourHourSlot(slot.start) || fourHourSlot(slot.start).end !== slot.end)) {
    return 'هر بازه باید دقیقاً ۴ ساعت باشد و تا پایان همان روز تمام شود.';
  }
  const ordered = [...slots].sort((a, b) => a.start.localeCompare(b.start));
  if (ordered.some((slot, index) => index > 0 && slot.start < ordered[index - 1].end)) {
    return 'بازه‌های کاری نباید با هم هم‌پوشانی داشته باشند.';
  }
  return '';
}

export function savedSlots(info) {
  if (Array.isArray(info.slots)) return info.slots;
  const previous = fourHourSlot(info.start);
  return previous && previous.end === info.end ? [previous] : [];
}
