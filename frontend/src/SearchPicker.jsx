import { useEffect, useRef, useState } from 'react';
import { Icon } from './components.jsx';

export default function SearchPicker({ id, label, options, value, onChange, placeholder, disabled = false, keepSelection = false }) {
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [query, setQuery] = useState('');
  const rootRef = useRef(null);
  const selected = options.find(option => option.value === value);
  const normalizedQuery = query.trim().toLocaleLowerCase();
  const filteredOptions = options.filter(option => option.label.trim().toLocaleLowerCase().startsWith(normalizedQuery));

  useEffect(() => {
    const closeOutside = event => {
      if (!rootRef.current?.contains(event.target)) {
        setOpen(false);
        setQuery('');
      }
    };
    document.addEventListener('pointerdown', closeOutside);
    return () => document.removeEventListener('pointerdown', closeOutside);
  }, []);

  useEffect(() => {
    const item = open && rootRef.current?.querySelector('[data-active]');
    if (!item) return;
    const list = item.parentElement;
    if (item.offsetTop < list.scrollTop) list.scrollTop = item.offsetTop;
    else if (item.offsetTop + item.offsetHeight > list.scrollTop + list.clientHeight)
      list.scrollTop = item.offsetTop + item.offsetHeight - list.clientHeight;
  }, [active, open]);

  function choose(option) {
    onChange(option.value);
    setOpen(false);
    setQuery('');
    setActive(0);
  }

  return <div className="search-picker" ref={rootRef} onBlur={event => {
    if (!event.currentTarget.contains(event.relatedTarget)) { setOpen(false); setQuery(''); setActive(0); }
  }}>
    <input
      id={id}
      type="search"
      role="combobox"
      aria-label={label}
      aria-expanded={open}
      aria-activedescendant={open && filteredOptions[active] ? `${id}-option-${active}` : undefined}
      onClick={() => setOpen(true)}
      aria-controls={`${id}-options`}
      aria-autocomplete="list"
      autoComplete="off"
      disabled={disabled}
      placeholder={placeholder}
      value={open ? query : selected?.label || ''}
      onFocus={() => { setQuery(''); setOpen(true); }}
      onChange={event => { setQuery(event.target.value); setActive(0); setOpen(true); if (value && !keepSelection) onChange(''); }}
      onKeyDown={event => {
        if (event.key === 'Escape' && open) { event.preventDefault(); setOpen(false); setQuery(''); setActive(0); }
        if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
          event.preventDefault();
          setOpen(true);
          setActive(index => Math.max(0, Math.min(filteredOptions.length - 1, index + (event.key === 'ArrowDown' ? 1 : -1))));
        }
        if (event.key === 'Enter' && open) { event.preventDefault(); if (filteredOptions[active]) choose(filteredOptions[active]); }
      }}
    />
    <Icon name="chevron" />
    {open && <div className="picker-options" id={`${id}-options`} role="listbox">
      {filteredOptions.map((option, index) => <button
        type="button"
        role="option"
        id={`${id}-option-${index}`}
        tabIndex={-1}
        onMouseDown={event => event.preventDefault()}
        data-active={index === active ? true : undefined}
        aria-selected={value === option.value}
        className={index === active ? 'suggested' : ''}
        key={option.value}
        onClick={() => choose(option)}
      >{option.label}</button>)}
      {!filteredOptions.length && <p className="picker-empty">موردی پیدا نشد.</p>}
    </div>}
  </div>;
}
