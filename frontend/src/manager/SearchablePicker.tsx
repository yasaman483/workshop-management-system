import { useState, useRef, useEffect } from 'react'

export interface PickerOption {
  value: string
  label: string
}

export default function SearchablePicker({
  id,
  label,
  options,
  value,
  onChange,
  placeholder,
  multiple = false,
  required = false,
  showAllOption = true,
  suggestFirst = false,
  startsWithQuery = false,
}: {
  id: string
  label: string
  options: PickerOption[]
  value: string | string[]
  onChange: (value: string | string[]) => void
  placeholder: string
  multiple?: boolean
  required?: boolean
  showAllOption?: boolean
  suggestFirst?: boolean
  startsWithQuery?: boolean
}) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const rootRef = useRef<HTMLDivElement>(null)
  const inputRef = useRef<HTMLInputElement>(null)
  const selectedValues = Array.isArray(value) ? value : value ? [value] : []
  const selectedOptions = options.filter((option) => selectedValues.includes(option.value))
  const normalizedQuery = query.trim().toLocaleLowerCase()
  const filteredOptions = options.filter((option) => {
    const name = option.label.trim().toLocaleLowerCase()
    return startsWithQuery ? name.startsWith(normalizedQuery) : name.includes(normalizedQuery)
  })
  const displayValue = open
    ? query
    : multiple
      ? ''
      : selectedOptions[0]?.label ?? ''

  useEffect(() => {
    const closeOutside = (event: PointerEvent) => {
      if (!rootRef.current?.contains(event.target as Node)) {
        setOpen(false)
        setQuery('')
      }
    }
    document.addEventListener('pointerdown', closeOutside)
    return () => document.removeEventListener('pointerdown', closeOutside)
  }, [])

  useEffect(() => {
    inputRef.current?.setCustomValidity(
      required && selectedValues.length === 0 ? `${label} را از فهرست انتخاب کنید.` : '',
    )
  }, [label, required, selectedValues.length])

  function choose(option: PickerOption) {
    if (multiple) {
      onChange(
        selectedValues.includes(option.value)
          ? selectedValues.filter((item) => item !== option.value)
          : [...selectedValues, option.value],
      )
      setQuery('')
      inputRef.current?.focus()
      return
    }
    onChange(option.value)
    setOpen(false)
    setQuery('')
  }

  return (
    <div className={multiple ? 'search-picker multi-picker' : 'search-picker'} ref={rootRef}>
      <input
        ref={inputRef}
        id={id}
        type="search"
        role="combobox"
        aria-label={label}
        aria-expanded={open}
        aria-controls={`${id}-options`}
        aria-autocomplete="list"
        aria-required={required}
        autoComplete="off"
        placeholder={placeholder}
        value={displayValue}
        onFocus={() => {
          setQuery('')
          setOpen(true)
        }}
        onChange={(event) => {
          setQuery(event.target.value)
          setOpen(true)
          if (!multiple) onChange('')
        }}
        onKeyDown={(event) => {
          if (event.key === 'Escape') {
            setOpen(false)
            setQuery('')
          } else if (event.key === 'Enter' && open && filteredOptions[0]) {
            event.preventDefault()
            choose(filteredOptions[0])
          }
        }}
      />
      {selectedOptions.length > 0 && multiple && (
        <div className="picker-chips" aria-label="انتخاب‌های ثبت‌شده">
          {selectedOptions.map((option) => (
            <button type="button" key={option.value} onClick={() => choose(option)}>
              {option.label}<span aria-hidden="true">×</span>
            </button>
          ))}
        </div>
      )}
      {open && (
        <div className="picker-options" id={`${id}-options`} role="listbox" aria-multiselectable={multiple}>
          {!required && !multiple && showAllOption && (
            <button type="button" role="option" aria-selected={selectedValues.length === 0} onClick={() => { onChange(''); setOpen(false); setQuery('') }}>
              همهٔ موارد
            </button>
          )}
          {filteredOptions.map((option, index) => {
            const selected = selectedValues.includes(option.value)
            return (
              <button
                type="button"
                role="option"
                aria-selected={selected}
                className={selected ? 'selected' : suggestFirst && query.trim() && index === 0 ? 'suggested' : ''}
                key={option.value}
                onClick={() => choose(option)}
              >
                {multiple && <span className="picker-check">{selected ? '✓' : ''}</span>}
                {option.label}
              </button>
            )
          })}
          {filteredOptions.length === 0 && <p className="picker-empty">موردی پیدا نشد.</p>}
        </div>
      )}
    </div>
  )
}
