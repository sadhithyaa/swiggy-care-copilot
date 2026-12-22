import {useEffect, useRef, useState} from 'react'
import {createRoot} from 'react-dom/client'
import {
  Activity, ArrowUpRight, Bot, BookOpen, ChevronRight, CircleCheck, CircleDashed,
  CircleX, FlaskConical, Gauge, Headset, LayoutDashboard, Menu, MessagesSquare,
  PanelLeft, RefreshCw, Server, ShieldCheck, Tags, X, type LucideIcon,
} from 'lucide-react'
import {api, type Health} from './api'
import {Assistant} from './Assistant'
import {Delivery} from './Delivery'
import {Refund} from './Refund'
import {Triage} from './Triage'
import '@fontsource-variable/inter'
import './style.css'

const pages = [
  {key:'overview', name:'Overview', icon:LayoutDashboard, detail:'Monitor system readiness and access your care tools.'},
  {key:'refund-risk', name:'Refund risk', icon:Gauge, color:'orange', detail:'Assess refund request risk for a completed order.'},
  {key:'ticket-triage', name:'Ticket triage', icon:Tags, color:'violet', detail:'Classify support tickets and check model confidence.'},
  {key:'policy-assistant', name:'Policy assistant', icon:MessagesSquare, color:'teal', detail:'Look up care policies and check order compensation.'},
]
const routes = [
  ['/health','Service readiness and versions'],
  ['/predict-risk','Completed order assessment'],
  ['/triage','Ticket category and confidence'],
  ['/ask','Session-based policy and order assistance'],
]
function Reference() {
  const dialog = useRef<HTMLDialogElement>(null)
  return <>
    <button className="nav-item" onClick={()=>dialog.current?.showModal()}><BookOpen/>API reference<ArrowUpRight className="ml-auto"/></button>
    <dialog ref={dialog} aria-label="API reference">
      <div className="row"><h2>API reference</h2><button className="plain" aria-label="Close" onClick={()=>dialog.current?.close()}><X/></button></div>
      <p className="mt-3">Local FastAPI routes via the frontend proxy</p>
      {routes.map(([path, description], i)=><div className="endpoint" key={path}>
        <code>{i ? 'POST' : 'GET'} /api{path}</code><p>{description}</p>
      </div>)}
      <a href="/api/openapi.json" target="_blank" rel="noreferrer" className="secondary">Open OpenAPI schema <ArrowUpRight/></a>
    </dialog>
  </>
}

function Overview({health, offline}: {health?: Health; offline: boolean}) {
  const services: [LucideIcon,string,string,boolean | undefined][] = [
    [Gauge, 'Refund risk model', 'XGBoost', health && !!health.model_version],
    [Tags, 'Ticket classifier', 'MiniLM + MLP', health?.ticket_classifier],
    [BookOpen, 'Policy retrieval', 'MiniLM semantic search', health?.policy_retrieval],
    [Bot, 'Care agent', 'Tool-based agent', health?.agent],
  ]
  const ready = services.filter(row => row[3]).length
  const ok = health?.status === 'ok'
  const heading = offline ? 'Backend unavailable' : !health ? 'Checking services…' :
    ok ? 'All systems operational' : 'Some services unavailable'
  return <>
    <section className="hero" aria-label="System status" aria-live="polite">
      <Delivery/>
      <div className="hero-content">
        <div className={'system ' + (ok ? 'mint' : offline || health ? 'amber' : '')}><Activity/>System status</div>
        <h2>{heading}</h2>
        {offline && <p>Start the local API and refresh status.</p>}
        <dl>{[
          ['Services ready',health ? ready + ' / ' + services.length : '—'],
          ['API version',health ? 'v'+health.api_version : '—'],
          ['Risk model',health?.model_version ?? '—']
        ].map(([label, value])=><div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
      </div>
    </section>
    <section className="block-section"><h2>Quick actions</h2>
      <div className="quick">{pages.slice(1).map(({key, icon:Icon, name, color, detail})=>
        <a className="panel action" href={'#'+key} key={key}>
          <div className="row"><span className={'icon '+color}><Icon/></span><ArrowUpRight className="arrow"/></div>
          <h3>{name}</h3><p>{detail}</p>
        </a>)}</div>
    </section>
    <section className="block-section">
      <div className="row"><h2>Service readiness</h2><span className="muted fine">Startup checks</span></div>
      <div className="panel services">
        {services.map(([Icon,name,source,status])=>{
          const State = status===undefined ? CircleDashed : status ? CircleCheck : CircleX
          return <div className="service" key={name}>
            <Icon/><strong>{name}</strong><span className="muted">{source}</span>
            <span className={'badge '+(status===undefined?'':status?'mint':'amber')}><State/>
              {status===undefined ? offline?'Unknown':'Checking' : status?'Ready':'Unavailable'}
            </span>
          </div>
        })}
      </div>
    </section>
  </>
}

function App() {
  const [route, setRoute] = useState(location.hash.slice(1))
  const [compact, setCompact] = useState(false)
  const drawer = useRef<HTMLDialogElement>(null)
  const [health,setHealth] = useState<Health>()
  const [checked,setChecked] = useState('')
  const [busy,setBusy] = useState(false)
  const lock = useRef(false)
  const page = pages.find(p=>p.key===route) ?? pages[0]
  const offline = !!checked && !health
  async function refresh() {
    if(lock.current) return
    lock.current = true
    setBusy(true)
    try { setHealth(await api.health()) } catch { setHealth(undefined) }
    finally {
      setChecked(new Date().toLocaleTimeString([], {hour:'2-digit',minute:'2-digit',second:'2-digit'}))
      lock.current = false
      setBusy(false)
    }
  }
  useEffect(()=>{
    refresh()
    const timer = setInterval(refresh, 60000)
    const navigate = () => {
      setRoute(location.hash.slice(1))
      window.scrollTo(0,0)
      document.querySelector('main')?.focus()
    }
    window.addEventListener('hashchange',navigate)
    return () => {clearInterval(timer);window.removeEventListener('hashchange',navigate)}
  },[])
  useEffect(()=>{document.title = page.name+' · Care Copilot'},[page])
  function nav(mobile = false) {
    return <>
      <div className="brand"><div className="logo"><Headset/></div>Care Copilot
        {mobile && <button className="plain ml-auto" aria-label="Close navigation" onClick={()=>drawer.current?.close()}><X/></button>}</div>
      <nav aria-label="Main navigation"><div className="eyebrow">Workspace</div>
        {pages.map(({key,icon:Icon,name})=><a key={key} href={'#'+key} className="nav-item"
          onClick={()=>drawer.current?.close()} aria-current={key===page.key?'page':undefined}><Icon/>{name}</a>)}
      </nav>
      <div className="nav-bottom"><Reference/>
        <div className="environment"><Server/><div><strong>Local environment</strong><p>CPU inference</p></div></div>
      </div>
    </>
  }
  return <div className={'shell '+(compact?'compact':'')}>
    <aside className="sidebar">{nav()}</aside>
    <dialog className="drawer" ref={drawer} aria-label="Navigation">{nav(true)}</dialog>
    <header>
      <button className="plain desktop" aria-label="Toggle sidebar" aria-expanded={!compact} onClick={()=>setCompact(!compact)}><PanelLeft/></button>
      <button className="plain mobile" aria-label="Open navigation" onClick={()=>drawer.current?.showModal()}><Menu/></button>
      <span className="crumb">Workspace <ChevronRight/></span><strong>{page.name}</strong>
      <span className="simulation"><FlaskConical/>Synthetic data</span>
      <span className={'connection '+(health?.status==='ok'?'mint':offline||health?'amber':'')} role="status"><i/>
        {offline?'API offline':!health?'Connecting':health.status==='ok'?'API online':'Degraded'}</span>
    </header>
    <main tabIndex={-1}>
      <div className="row page-title">
        <div><h1>{page.name}</h1><p>{page.detail}</p></div>
        <div className="refresh">
          {checked && <span className="muted fine">Checked {checked}</span>}
          <button className="secondary" aria-label="Refresh status" onClick={refresh} disabled={busy}>
            <RefreshCw className={busy?'animate-spin':''}/><span>{busy?'Checking…':'Refresh'}</span>
          </button>
        </div>
      </div>
      {page.key==='overview' && <Overview health={health} offline={offline}/>}
      <div hidden={page.key!=='refund-risk'}><Refund/></div>
      <div hidden={page.key!=='ticket-triage'}><Triage/></div>
      <div hidden={page.key!=='policy-assistant'}><Assistant active={page.key==='policy-assistant'}/></div>
    </main>
  </div>
}
createRoot(document.getElementById('root')!).render(<App/>)
