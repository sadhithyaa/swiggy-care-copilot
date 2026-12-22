import {useEffect, useRef, useState} from 'react'
import {ArrowUp, Bot, ChevronRight, Clock3, CreditCard, MessagesSquare, Plus, Tag, UserRound} from 'lucide-react'
import {api, type Reply, type Observation} from './api'
import {Loading, Problem, readable, useTask} from './shared'

const suggestions = [
  {icon: CreditCard, text: 'How long does a card refund take?'},
  {icon: Tag, text: 'Can I use two promo codes next time?'},
  {icon: Clock3, text: 'My order ORD000266 was very late.'},
]

function newSession() {
  const id = crypto.randomUUID()
  sessionStorage.setItem('care-session', id)
  return id
}
function Facts({data}: {data: Observation}) {
  return <dl className="facts">{Object.entries(data).map(([k,v]) =>
    <div key={k}><dt>{readable(k)}</dt><dd>{typeof v === 'string' ? v : JSON.stringify(v)}</dd></div>)}</dl>
}
function Answer({reply}: {reply: Reply}) {
  return <div className="bubble">
    <div className="answer">{reply.answer.split(/(\[P\d+\])/).map((part,i) =>
      /^\[P\d+\]$/.test(part) ? <span key={i} className="citation">{part}</span> : part)}</div>
    <details><summary><ChevronRight/>Observations</summary>
      {reply.observations.map((o,i) => <Facts data={o} key={i}/>)}
    </details>
    <details><summary><ChevronRight/>Execution trace · {reply.trace.length}</summary>
      {reply.trace.map((event, i) => <section key={i} className="event">
        <strong>{i+1}. {readable(event.action)}</strong><p>{event.thought}</p>
        <h4>Input</h4><Facts data={event.action_input}/>
        <h4>Observation</h4><Facts data={event.observation}/>
      </section>)}
    </details>
  </div>
}
export function Assistant({active}: {active: boolean}) {
  const [session, setSession] = useState(() => sessionStorage.getItem('care-session') || newSession())
  const [messages, setMessages] = useState<{query: string; reply: Reply}[]>([])
  const [draft, setDraft] = useState('')
  const task = useTask<Reply>()
  const log = useRef<HTMLDivElement>(null)
  const input = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    if (active && log.current) log.current.scrollTop = log.current.scrollHeight
  }, [messages, active, task.pending])

  async function send(query: string) {
    if (!query.trim() || task.pending) return
    const reply = await task.run(() => api.ask(query.trim(), session))
    if (reply) {
      setMessages(rows => [...rows, {query, reply}])
      setDraft('')
    } else setDraft(query)
    if (active) requestAnimationFrame(() => input.current?.focus())
  }
  return <section className="panel chat">
    <div className="row chat-top"><h2><MessagesSquare/>Conversation</h2>
      <button className="secondary" disabled={task.pending} onClick={() => {
        setSession(newSession()); setMessages([]); setDraft(''); task.reset()
      }}><Plus/>New chat</button></div>
    <div className="messages" ref={log} role="log" aria-label="Conversation">
      {!messages.length && !task.pending && <div className="welcome">
        <div className="icon orange"><Bot/></div><h2>How can I help?</h2>
        <p>Ask about a policy or check a synthetic order.</p>
        {suggestions.map(({text, icon: Icon}) => <button key={text} className="suggestion" onClick={() => send(text)}><Icon/>{text}<ChevronRight/></button>)}
      </div>}
      {messages.map(({query,reply},i) => <div key={i}>
        <div className="message mine"><UserRound/><div className="bubble">{query}</div></div>
        <div className="message"><Bot/><Answer reply={reply}/></div>
      </div>)}
      {task.pending && <Loading>Checking your request…</Loading>}
    </div>
    <form className="composer" onSubmit={e => {e.preventDefault(); send(draft)}}>
      <Problem message={task.error}/>
      <div><textarea ref={input} aria-label="Message" placeholder="Ask about a policy or order…" rows={2} maxLength={2000}
        value={draft} readOnly={task.pending} onChange={e => {setDraft(e.target.value); task.reset()}}
        onKeyDown={e => {if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
          e.preventDefault(); e.currentTarget.form?.requestSubmit()
        }}}/>
        <button className="primary" aria-label="Send message" disabled={!draft.trim() || task.pending}><ArrowUp/></button>
      </div>
      <p>Local simulation · No refunds or credits are issued. Verify policy matches.</p>
    </form>
  </section>
}
