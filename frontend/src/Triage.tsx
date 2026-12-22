import {ArrowRight, Tags, ScanText} from 'lucide-react'
import {useState} from 'react'
import {api, type Classification} from './api'
import {Loading, Problem, percent, readable, Review, useTask} from './shared'

const examples = [
  ['Late delivery', 'my order has not arrived and it is late'],
  ['Food quality', 'The food was cold and tasted stale when it arrived'],
]
export function Triage() {
  const [text, setText] = useState('')
  const task = useTask<Classification>()
  function edit(next: string) { setText(next); task.reset() }
  const score = task.result
  return <div className="split">
    <form className="panel editor" onSubmit={e => {
      e.preventDefault()
      if (!text.trim()) return task.setError('Enter a ticket message before classifying.')
      task.run(() => api.triage(text.trim()))
    }}>
      <h2>Customer ticket</h2>
      <label className="mt-6">Ticket message
        <textarea disabled={task.pending} rows={7} maxLength={2000} value={text}
          placeholder="Paste the customer’s message here…" onChange={e => edit(e.target.value)}/>
      </label>
      <p className="text-right text-xs">{text.length} / 2,000</p>
      <div className="flex gap-2 items-center flex-wrap"><p>Examples</p>
        {examples.map(([name, message]) => <button key={name} type="button" className="chip" disabled={task.pending} onClick={() => edit(message)}>{name}</button>)}</div>
      <Problem message={task.error}/>
      <div className="row pt-6">
        <button type="button" className="plain" onClick={() => edit('')} disabled={task.pending || !text}>Clear</button>
        <button disabled={task.pending} className="primary">{task.pending ? <Loading>Classifying…</Loading> : <>Classify ticket <ArrowRight/></>}</button>
      </div>
    </form>
    <aside className="panel result" aria-live="polite"><h2><Tags/>Classification</h2>
      {score ? <>
        <p className="mt-8">Predicted category</p><h3 className="my-2 text-xl">{readable(score.category)}</h3>
        <div className="row mt-6"><p>Confidence</p><strong>{percent(score.confidence)}</strong></div>
        <progress aria-label="Confidence" className="my-3" max="1" value={score.confidence}/>
        <Review flag={score.human_review}/>
      </> : <div className="empty"><ScanText/>{task.pending ? 'Analyzing ticket…' : 'Submit a ticket to see its category, confidence and review status.'}</div>}
      <p className="note">Confidence is a model estimate. Check messages with multiple issues manually.</p>
    </aside>
  </div>
}
