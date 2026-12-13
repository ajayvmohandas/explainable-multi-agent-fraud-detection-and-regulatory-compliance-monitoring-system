import { useEffect, useRef, useState, type FocusEvent } from 'react'
import { Link, NavLink, useLocation } from 'react-router-dom'
import type { Identity } from './api'
import { label } from './components'

const dataLinks = [
  ['/monitoring', 'Monitoring'],
  ['/transactions', 'Transactions'],
  ['/alerts', 'Alerts'],
  ['/replay', 'Replay'],
]
type Menu = 'data' | 'settings' | 'help' | 'account'

export function BrandIdentity() {
  return <><span className="brand-mark" aria-hidden="true">✦</span><span className="brand-name">FraudTrace
    <small>Multi-Agent Payment Fraud Detection and Compliance Monitoring</small></span></>
}

export function AppHeader({ user, signOut, signingOut }: {
  user: Identity; signOut: () => void; signingOut: boolean
}) {
  const { pathname } = useLocation()
  const [menu, setMenu] = useState<Menu | null>(null)
  const [drawerOpen, setDrawerOpen] = useState(false)
  const drawerToggle = useRef<HTMLButtonElement>(null)
  const drawerClose = useRef<HTMLButtonElement>(null)
  const toggle = (next: Menu) => setMenu(current => current === next ? null : next)
  useEffect(() => { if (drawerOpen) drawerClose.current?.focus() }, [drawerOpen])

  function followLink() {
    setMenu(null)
    setDrawerOpen(false)
  }

  function dismissDrawer() {
    followLink()
    drawerToggle.current?.focus()
  }

  function closeMenuOnBlur(event: FocusEvent<HTMLElement>) {
    if (!event.currentTarget.contains(event.relatedTarget)) setMenu(null)
  }

  const dataActive = pathname.startsWith('/cases/') || dataLinks.some(([path]) => pathname === path)
  const account = <><strong>{user.username}</strong><p>{label(user.role)} account</p>
    <button className="outline-button" type="button" disabled={signingOut} onClick={signOut}>
      {signingOut ? 'Signing out…' : 'Sign out'}
    </button></>

  return <>
    <header className="app-header" onKeyDown={event => { if (event.key === 'Escape') setMenu(null) }}
      onBlur={closeMenuOnBlur}>
      <button ref={drawerToggle} className="header-icon drawer-toggle" type="button" aria-label="Open navigation"
        aria-expanded={drawerOpen} aria-controls="app-sidebar" onClick={() => { setMenu(null); setDrawerOpen(true) }}>
        <span className="drawer-icon" aria-hidden="true" />
      </button>
      <Link to="/fraud-prediction" className="brand" onClick={followLink}><BrandIdentity /></Link>
      <div className="header-actions">
        <div className="header-menu">
          <button className="header-icon" type="button" aria-label="Help" aria-expanded={menu === 'help'}
            onClick={() => toggle('help')}><span className="help-icon" aria-hidden="true">?</span></button>
          {menu === 'help' && <div className="header-popover">
            <strong>Analyze a transaction</strong>
            <p>Enter a payment or load the sample record, then review the model result and case evidence.</p>
          </div>}
        </div>
        <div className="header-menu">
          <button className="header-icon profile-button" type="button" aria-label="Account" aria-expanded={menu === 'account'}
            onClick={() => toggle('account')}><span className="profile-icon" aria-hidden="true" /></button>
          {menu === 'account' && <div className="header-popover">{account}</div>}
        </div>
      </div>
    </header>
    {drawerOpen && <div className="drawer-scrim" aria-hidden="true" onClick={dismissDrawer} />}
    <aside id="app-sidebar" className={'app-sidebar' + (drawerOpen ? ' is-open' : '')}
      onBlur={closeMenuOnBlur} onKeyDown={event => {
        if (event.key === 'Escape') {
          if (drawerOpen) dismissDrawer()
          else setMenu(null)
        }
      }}>
      <button ref={drawerClose} className="header-icon drawer-close" type="button" aria-label="Close navigation"
        onClick={dismissDrawer}><span aria-hidden="true">×</span></button>
      <nav className="app-tabs" aria-label="Main navigation">
        <NavLink to="/fraud-prediction" onClick={followLink}>Fraud Prediction</NavLink>
        <NavLink to="/models" onClick={followLink}>Model &amp; Thresholds</NavLink>
        <div className="sidebar-menu">
          <button className={dataActive ? 'active' : ''} type="button" aria-expanded={menu === 'data'}
            onClick={() => toggle('data')}>Data<span className="sidebar-chevron" aria-hidden="true" /></button>
          {menu === 'data' && <div className="sidebar-options">
            {dataLinks.map(([path, title]) => <NavLink key={path} to={path} onClick={followLink}>{title}</NavLink>)}
          </div>}
        </div>
        <div className="sidebar-menu">
          <button type="button" aria-expanded={menu === 'settings'} onClick={() => toggle('settings')}>
            Settings<span className="sidebar-chevron" aria-hidden="true" /></button>
          {menu === 'settings' && <div className="sidebar-options sidebar-account">{account}</div>}
        </div>
      </nav>
    </aside>
  </>
}
