import { useEffect, useRef, useState } from 'react';
import { Icon } from './components.jsx';

export default function SearchPicker({ id, label, options, value, onChange, placeholder, disabled = false }) {
  const [open, setOpen] = useState(false);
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

  function choose(option) {
    onChange(option.value);
    setOpen(false);
    setQuery('');
  }

  return <div className="search-picker" ref={rootRef}>
    <input
      id={id}
      type="search"
      role="combobox"
      aria-label={label}
      aria-expanded={open}
      aria-controls={`${id}-options`}
      aria-autocomplete="list"
      autoComplete="off"
      disabled={disabled}
      placeholder={placeholder}
      value={open ? query : selected?.label || ''}
      onFocus={() => { setQuery(''); setOpen(true); }}
      onChange={event => { setQuery(event.target.value); setOpen(true); onChange(''); }}
      onKeyDown={event => {
        if (event.key === 'Escape') { setOpen(false); setQuery(''); }
        if (event.key === 'Enter' && open && filteredOptions[0]) { event.preventDefault(); choose(filteredOptions[0]); }
      }}
    />
    <Icon name="chevron" />
    {open && <div className="picker-options" id={`${id}-options`} role="listbox">
      {filteredOptions.map((option, index) => <button
        type="button"
        role="option"
        aria-selected={value === option.value}
        className={normalizedQuery && index === 0 ? 'suggested' : ''}
        key={option.value}
        onClick={() => choose(option)}
      >{option.label}</button>)}
      {!filteredOptions.length && <p className="picker-empty">موردی پیدا نشد.</p>}
    </div>}
  </div>;
}
