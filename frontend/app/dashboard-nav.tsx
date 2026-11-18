import Link from 'next/link';
import {labels} from '../lib/i18n';
import type {Language} from '../lib/data';

export default function DashboardNav({view, language}: {view: string; language: Language}) {
  const t = labels[language];
  const links = [
    {view: 'overview', href: '/', icon: '◫', label: t.overview},
    {view: 'signals', href: '/signals', icon: '≋', label: t.timeline},
    {view: 'cases', href: '/cases', icon: '◇', label: t.cases},
    {view: 'forecast-v3', href: '/research/forecast-v3', icon: '⌁', label: 'Forecast V3'},
    {view: 'forecast-original', href: '/research/forecast', icon: '◷', label: language === 'es' ? 'Forecast original' : 'Original forecast'},
  ];
  return <aside className="dashboard-sidebar">
    <Link className="brand" href="/"><span className="brand-mark">◉</span><span>ACTUARIAL<br/><b>SIGNAL RADAR</b></span></Link>
    <span className="nav-label">WORKSPACE / HONDURAS</span>
    <nav aria-label={language === 'es' ? 'Navegación principal' : 'Main navigation'}>
      {links.map(item => <Link key={item.view} className={view === item.view ? 'active' : ''}
        aria-current={view === item.view ? 'page' : undefined} href={item.href}>
        <span aria-hidden="true">{item.icon}</span>{item.label}
      </Link>)}
    </nav>
    <div className="sidebar-bottom"><span className="dot"/> CNBS HONDURAS<p>{t.saved}</p>
      <div className="side-method">ROBUST Z / 12M<br/>TREND + SEASONALITY</div>
    </div>
  </aside>;
}
