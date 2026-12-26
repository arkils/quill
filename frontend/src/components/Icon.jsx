const PATHS = {
  history: (
    <>
      <circle cx="12" cy="12" r="8" />
      <path d="M12 8v4l3 2" />
    </>
  ),
  settings: (
    <>
      <circle cx="12" cy="12" r="3" />
      <path d="M12 3.5v2.2M12 18.3v2.2M4.9 6.5l1.6 1.6M17.5 15.9l1.6 1.6M3.5 12h2.2M18.3 12h2.2M4.9 17.5l1.6-1.6M17.5 8.1l1.6-1.6" />
    </>
  ),
  knowledge: (
    <>
      <path d="M5 5.5h6.5A2.5 2.5 0 0 1 14 8v11H7.5A2.5 2.5 0 0 0 5 21.5V5.5Z" />
      <path d="M19 5.5h-6.5A2.5 2.5 0 0 0 10 8v11h6.5A2.5 2.5 0 0 1 19 21.5V5.5Z" />
    </>
  ),
  language: (
    <>
      <path d="M5 6.5h14v8.5H9l-4 3.5V6.5Z" />
      <path d="M8.5 10h7M8.5 12.5h4.5" />
    </>
  ),
  template: (
    <>
      <rect x="5" y="4.5" width="14" height="15" rx="2" />
      <path d="M8 9h8M8 12h8M8 15h5" />
    </>
  ),
  model: (
    <>
      <circle cx="8" cy="12" r="3" />
      <path d="M11 12h8M16 12v3" />
    </>
  ),
  config: (
    <>
      <path d="M5 8h14M5 16h14" />
      <circle cx="9" cy="8" r="1.6" />
      <circle cx="15" cy="16" r="1.6" />
    </>
  ),
  plus: <path d="M12 6v12M6 12h12" />,
  refresh: (
    <>
      <path d="M19 12a7 7 0 1 1-2-4.9" />
      <path d="M19 5.5V9h-3.5" />
    </>
  ),
  upload: (
    <>
      <path d="M12 16V7" />
      <path d="M8.5 10.5 12 7l3.5 3.5" />
      <path d="M6 17.5h12" />
    </>
  ),
  link: (
    <>
      <path d="M10 13.5 8.2 15.3a3 3 0 0 1-4.2-4.2L6.8 8.3" />
      <path d="M14 10.5 15.8 8.7a3 3 0 0 1 4.2 4.2L17.2 15.7" />
      <path d="M9.5 14.5 14.5 9.5" />
    </>
  ),
  note: (
    <>
      <path d="M7 4.5h7l4 4V19.5H7V4.5Z" />
      <path d="M14 4.5V9h4.5" />
    </>
  ),
  image: (
    <>
      <rect x="4.5" y="6" width="15" height="12" rx="2" />
      <circle cx="9" cy="10" r="1.3" />
      <path d="m8 16 3-3 2.2 2.2L16 12.5 19.5 16" />
    </>
  ),
  mic: (
    <>
      <rect x="9" y="4.5" width="6" height="10" rx="3" />
      <path d="M7 11.5a5 5 0 0 0 10 0" />
      <path d="M12 16.5V19.5" />
    </>
  ),
  send: (
    <>
      <path d="M5 12h12" />
      <path d="m13 7 5 5-5 5" />
    </>
  ),
  copy: (
    <>
      <rect x="8" y="8" width="10" height="11" rx="1.5" />
      <path d="M6 15.5V6.5A1.5 1.5 0 0 1 7.5 5H15" />
    </>
  ),
  edit: (
    <>
      <path d="M5 19h4l9.5-9.5-4-4L5 15v4Z" />
      <path d="m13.5 6.5 4 4" />
    </>
  ),
  trash: (
    <>
      <path d="M5 8h14" />
      <path d="M9.5 8V6.5h5V8" />
      <path d="M8 8v10.5h8V8" />
    </>
  ),
  menu: <path d="M5 7.5h14M5 12h14M5 16.5h14" />,
  chat: (
    <>
      <path d="M5 6.5h14v9H10l-5 3.5V6.5Z" />
    </>
  ),
  pdf: (
    <>
      <path d="M7 4.5h7l4 4V19.5H7V4.5Z" />
      <path d="M14 4.5V9h4.5" />
      <path d="M9 14.5h6" />
    </>
  ),
  sheet: (
    <>
      <rect x="5" y="5" width="14" height="14" rx="1.5" />
      <path d="M5 10h14M5 14.5h14M10 5v14M14.5 5v14" />
    </>
  ),
  doc: (
    <>
      <path d="M7 4.5h7l4 4V19.5H7V4.5Z" />
      <path d="M14 4.5V9h4.5" />
      <path d="M9 12.5h6M9 15.5h4" />
    </>
  ),
  file: (
    <>
      <path d="M7 4.5h7l4 4V19.5H7V4.5Z" />
      <path d="M14 4.5V9h4.5" />
    </>
  ),
  txt: (
    <>
      <path d="M7 4.5h7l4 4V19.5H7V4.5Z" />
      <path d="M14 4.5V9h4.5" />
      <path d="M9.5 13h5M9.5 16h3.5" />
    </>
  ),
  url: (
    <>
      <circle cx="12" cy="12" r="8" />
      <path d="M4.5 12h15M12 4.5c2.2 2.4 3.3 4.9 3.3 7.5S14.2 17.1 12 19.5C9.8 17.1 8.7 14.6 8.7 12S9.8 6.9 12 4.5Z" />
    </>
  ),
  close: <path d="M7 7l10 10M17 7 7 17" />,
  down: (
    <>
      <path d="M12 6v12" />
      <path d="m7 13 5 5 5-5" />
    </>
  ),
}

export default function Icon({ name, size = 16, className = '' }) {
  return (
    <svg
      className={`quill-icon ${className}`.trim()}
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      {PATHS[name] || PATHS.file}
    </svg>
  )
}

export function ActionLabel({ icon, children }) {
  return (
    <span className="quill-action-label">
      <Icon name={icon} />
      <span>{children}</span>
    </span>
  )
}

export function sourceIconName(source) {
  if (source.type === 'url') {
    return 'url'
  }
  if (source.type === 'note') {
    return 'note'
  }
  const name = (source.name || '').toLowerCase()
  if (name.endsWith('.pdf')) {
    return 'pdf'
  }
  if (name.endsWith('.xlsx') || name.endsWith('.xls')) {
    return 'sheet'
  }
  if (name.endsWith('.docx') || name.endsWith('.doc')) {
    return 'doc'
  }
  if (name.endsWith('.txt')) {
    return 'txt'
  }
  return 'file'
}
