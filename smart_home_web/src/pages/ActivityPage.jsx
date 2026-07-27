import { useMemo, useState } from 'react'
import { AppHeader, Shell } from '../components/Layout'

const FILTERS = [
  { id: 'all', label: '전체' },
  { id: 'door', label: '자동문' },
  { id: 'window', label: '창문' },
  { id: 'package', label: '택배' },
  { id: 'ai', label: 'AI' },
]

const ACTIVITIES = [
  {
    id: 'door-open',
    category: 'door',
    icon: 'door_front',
    title: 'Door Opened',
    sub: 'PASSWORD_ACCEPTED · 빠른 열림',
  },
  {
    id: 'door-close',
    category: 'door',
    icon: 'lock',
    title: 'Door Closed',
    sub: 'CLOSING_SLOW 완료',
  },
  {
    id: 'door-pause',
    category: 'door',
    icon: 'sensors',
    title: 'Door Paused by Motion',
    sub: '닫힘 중 PIR 감지 · DOOR_WAIT',
  },
  {
    id: 'pkg-arrive',
    category: 'package',
    icon: 'package_2',
    title: 'Package Arrived',
    sub: '현관 앞 택배 감지 · OLED PACKAGE',
    bg: 'var(--tertiary-container)',
  },
  {
    id: 'pkg-pickup',
    category: 'package',
    icon: 'check_circle',
    title: 'Package Picked Up',
    sub: '기준 거리 복귀 · PACKAGE_PICKED_UP',
    bg: 'var(--tertiary-container)',
  },
  {
    id: 'rain',
    category: 'window',
    icon: 'water_drop',
    title: 'Rain Detected',
    sub: 'Auto Window closed',
    bg: '#1565c0',
  },
  {
    id: 'window-open',
    category: 'window',
    icon: 'window',
    title: 'Window Opened',
    sub: 'WINDOW_OPEN · 수동 열림 90°',
    bg: '#1565c0',
  },
  {
    id: 'ai-note',
    category: 'ai',
    type: 'ai',
    title: 'AI Context Note',
    sub: '환영 표정은 비밀번호 성공 시에만 표시',
  },
  {
    id: 'ai-welcome',
    category: 'ai',
    type: 'ai',
    title: 'WELCOME Animation',
    sub: 'PASSWORD_ACCEPTED · OLED WELCOME_1~4',
  },
]

function ActivityItem({ item }) {
  if (item.type === 'ai') {
    return (
      <div className="list-item">
        <div className="avatar">
          <img src="/assets/ai-character.png" alt="" className="pixel-char" style={{ width: 28, height: 28 }} />
        </div>
        <div>
          <span className="status-badge" style={{ marginBottom: 4 }}>AI</span>
          <strong style={{ display: 'block' }}>{item.title}</strong>
          <p className="muted" style={{ margin: '4px 0 0', fontSize: 12 }}>{item.sub}</p>
        </div>
      </div>
    )
  }

  return (
    <div className="list-item">
      <div className="avatar" style={item.bg ? { background: item.bg, color: '#fff' } : undefined}>
        <span className="material-symbols-outlined">{item.icon}</span>
      </div>
      <div>
        <strong>{item.title}</strong>
        <p className="muted" style={{ margin: '4px 0 0', fontSize: 12 }}>{item.sub}</p>
      </div>
    </div>
  )
}

export default function ActivityPage() {
  const [filter, setFilter] = useState('all')

  const items = useMemo(() => {
    if (filter === 'all') return ACTIVITIES
    return ACTIVITIES.filter((a) => a.category === filter)
  }, [filter])

  return (
    <Shell>
      <AppHeader showNotif />
      <main className="app-main">
        <h2 className="headline-lg">활동 기록</h2>
        <section className="chip-row" role="tablist" aria-label="활동 필터">
          {FILTERS.map((f) => (
            <button
              key={f.id}
              type="button"
              role="tab"
              aria-selected={filter === f.id}
              className={`chip${filter === f.id ? ' is-active' : ''}`}
              onClick={() => setFilter(f.id)}
            >
              {f.label}
            </button>
          ))}
        </section>
        <section className="card" style={{ paddingTop: 8, paddingBottom: 8 }}>
          {items.length === 0 ? (
            <p className="muted" style={{ margin: 16, textAlign: 'center' }}>이 카테고리의 기록이 없습니다.</p>
          ) : (
            items.map((item) => <ActivityItem key={item.id} item={item} />)
          )}
        </section>
      </main>
    </Shell>
  )
}
