export function Loading({ children = 'در حال دریافت اطلاعات…' }) {
  return <p className="empty" role="status">{children}</p>;
}

export function ErrorLine({ children }) {
  return children ? <p className="error" role="alert">{children}</p> : null;
}

export function StatusTag({ active, activeLabel = 'فعال', inactiveLabel = 'غیرفعال' }) {
  return <span className={`tag${active ? '' : ' tag-inactive'}`}>{active ? activeLabel : inactiveLabel}</span>;
}
