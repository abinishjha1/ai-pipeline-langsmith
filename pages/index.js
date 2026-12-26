import Head from 'next/head'
import { useState } from 'react'

const auth = process.env.NEXT_PUBLIC_SUPABASE_URL
const apikey = process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY

export default function Home(){
  const [token,login]=useState('')
  const [data,setData]=useState(null)
  const [model,select]=useState('')
  const [backup,setBackup]=useState('')
  const [messages,setMessages]=useState([])
  const [draft,stream]=useState('')
  const [busy,wait]=useState(false)
  const [error,warn]=useState('')
  const [session,reset]=useState('')
  const [metrics,stats]=useState({})
  const [options,configure]=useState({semantic:true,rerank:false})
  const [ratings,rate]=useState({})
  const active=data?.documents.filter(d=>d.active)||[]
  function clear(){
    reset(crypto.randomUUID())
    setMessages([])
    stream('')
  }
  async function run(action){
    if(busy)return
    wait(true)
    warn('')
    try{await action()}catch(e){warn(e.message)}finally{wait(false);stream('')}
  }
  async function api(path,opts={},key=token){
    const res=await fetch('/api/'+path,{...opts,headers:{...opts.headers,Authorization:'Bearer '+key},cache:'no-store'})
    if(!res.ok){
      const body=await res.json().catch(()=>({}))
      throw new Error(typeof body.detail==='string'?body.detail:'Request failed ('+res.status+'). Please retry.')
    }
    return path==='ask'?res:res.json()
  }
  async function refresh(key=token){
    const info=await api('workspace',{},key)
    setData(info)
    if(!info.providers.includes(model))select(info.providers[0]||'')
    clear()
    stats(await api('metrics',{},key))
  }
  function submit(action){
    return e=>{
      e.preventDefault()
      const form=e.currentTarget
      const fields=new FormData(form)
      run(()=>action(fields,form))
    }
  }
  async function signIn(fields){
    if(!auth?.startsWith('https://')||!apikey)throw new Error('Configure Supabase before signing in.')
    const res=await fetch(auth+'/auth/v1/token?grant_type=password',{method:'POST',headers:{apikey,'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(fields))})
    if(!res.ok)throw new Error('Sign-in failed. Check your email and password.')
    const key=(await res.json()).access_token
    await refresh(key)
    login(key)
  }
  async function ask(fields,form){
    const question=fields.get('question').trim()
    if(!question)return
    const res=await api('ask',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question,session,provider:model,fallback:backup||null,...options})})
    const reader=res.body.pipeThrough(new TextDecoderStream()).getReader()
    let buffer='',doneAnswer=false
    stream(question+'\n\n')
    while(true){
      const {done,value}=await reader.read()
      if(done)break
      buffer+=value
      const lines=buffer.split('\n')
      buffer=lines.pop()
      for(const line of lines){
        const event=JSON.parse(line)
        if(event.error)throw new Error(event.error)
        if(event.text)stream(old=>old+event.text)
        if(event.result){
          setMessages(old=>[...old,event.result])
          doneAnswer=true
          form.reset()
          stream('')
        }
      }
    }
    if(!doneAnswer)throw new Error('Answer interrupted. Retry your question.')
    stats(await api('metrics'))
  }
  const brand=<div className="brand">RAG</div>
  const notice=error&&<p role="alert" className="rounded-xl bg-red-50 p-3 text-red-800">{error}</p>
  return <><Head><title>RAG · Research workspace</title></Head>
  {!token?<main className="grid min-h-screen place-items-center p-5">
    <form className="panel grid gap-4 w-full max-w-sm" onSubmit={submit(signIn)}>
      {brand}<h1>Team sign in</h1>
      <small>Search your team’s documents and check answers against the original passages.</small>
      <input name="email" type="email" placeholder="Work email" aria-label="Work email" required/>
      <input name="password" type="password" placeholder="Password" aria-label="Password" required/>
      {notice}<button disabled={busy} className="primary">{busy?'Signing in…':'Sign in'}</button>
    </form></main>:
    <main className="max-w-6xl mx-auto px-4 pb-12">
      <header className="flex items-center justify-between py-6">{brand}<small>{data.role} · Private workspace</small>
      <button disabled={busy} onClick={()=>run(async()=>{
        try{await fetch(auth+'/auth/v1/logout?scope=local',{method:'POST',headers:{apikey,Authorization:'Bearer '+token}})}
        finally{location.reload()}
      })}>Sign out</button></header>
      <fieldset disabled={busy} className="grid gap-5 md:grid-cols-[300px_minmax(0,1fr)] items-start">
      <aside className="grid gap-4 min-w-0">
        <section className="panel grid gap-3">
          <strong>Library · {active.length}</strong>
          {data.documents.map(d=><div key={d.revision} className="border-t border-slate-100 pt-2 break-words">
            <p>{d.name}</p><small>v{d.version} · {d.count} passages · {d.active?d.audience:'Archived'}</small>
            {data.role==='admin'&&d.active&&d.logical.startsWith('upload:')&&<div><button onClick={()=>confirm('Archive '+d.name+'?')&&run(async()=>{await api('documents/'+d.revision,{method:'DELETE'});await refresh()})}>Archive</button></div>}
          </div>)}
          {data.role!=='viewer'&&<form className="grid gap-3 min-w-0" onSubmit={submit(async(fields,form)=>{
            await api('documents',{method:'POST',body:fields});form.reset();await refresh()
          })}>
            <input type="file" name="file" aria-label="PDF" accept=".pdf" required/>
            <small>Up to 15 MB. The same filename replaces the current version.</small>
            <select aria-label="Audience" name="audience"><option value="team">Entire team</option><option value="editor">Editors and admins</option>{data.role==='admin'&&<option value="admin">Admins only</option>}</select>
            <label><input type="checkbox" name="ocr" value="true"/>Read scanned pages</label>
            <button>Index PDF</button>
          </form>}
          <button onClick={()=>run(()=>refresh())}>Refresh & clear chat</button>
        </section>
        <details className="panel"><summary>Usage · 30 days</summary>
          {Object.entries(metrics).map(([k,v])=><div className="flex justify-between mt-2" key={k}><small>{k.replace('_',' ')}</small>{v==null?'Unpriced':k==='hit_rate'?Math.round(v*100)+'%':k==='cost'?'$'+v.toFixed(5):Number(v.toFixed(2))}</div>)}
          <small>Tokens and costs may be estimates. Admins see team totals.</small>
        </details>
      </aside>
      <section className="grid gap-4 min-w-0">
        <div className="panel grid gap-4">
          <div className="flex gap-3 flex-wrap items-center justify-between"><h1>Ask your documents</h1><button onClick={clear}>New chat</button></div>
          <div className="flex flex-wrap gap-3 items-center">
            <select value={model} aria-label="Provider" onChange={e=>{select(e.target.value);setBackup('')}}>{data.providers.map(m=><option key={m}>{m}</option>)}</select>
            <select value={backup} aria-label="Fallback" onChange={e=>setBackup(e.target.value)}><option value="">No fallback</option>{data.providers.filter(m=>m!==model).map(m=><option key={m} value={m}>Backup · {m}</option>)}</select>
            {Object.keys(options).map(k=><label key={k}><input type="checkbox" checked={options[k]} onChange={()=>configure({...options,[k]:!options[k]})}/>{k==='semantic'?'Semantic cache':'Rerank'}</label>)}
          </div>
          <small>{!active.length?'Add a PDF to start.':!model?'Configure a provider on the server.':'Your question, follow-up context and matching passages go to '+model+(backup?' and, if needed, '+backup:'')+'.'}</small>
        </div>
        {messages.map(m=><article className="panel grid gap-4 break-words" key={m.id}>
          <strong>{m.question}</strong><p className="whitespace-pre-wrap">{m.answer}</p>
          <details><summary>Sources · {m.sources.length}</summary>{m.sources.map((s,i)=><blockquote className="border-l-2 border-blue-500 pl-3 mt-4" key={i}><small>[{i+1}] {s.source_file} · v{s.version} · Page {s.page}</small><p>{s.preview}</p></blockquote>)}</details>
          <div className="flex gap-2 flex-wrap items-center"><small className="mr-auto">{m.metrics.provider} · {m.metrics.seconds}s · {m.metrics.cache==='miss'?'Generated':m.metrics.cache+' cache'}</small>
          {[1,-1].map(v=><button key={v} aria-pressed={ratings[m.id]===v} className={ratings[m.id]===v?'primary':''} onClick={()=>run(async()=>{await api('feedback/'+m.id+'?rating='+v,{method:'PUT'});rate({...ratings,[m.id]:v});stats(await api('metrics'))})}>{v===1?'Helpful':'Needs work'}</button>)}</div>
        </article>)}
        {busy&&<div role="status" className="panel whitespace-pre-wrap break-words">{draft?'Draft · checking citations\n'+draft:'Working…'}</div>}
        {notice}
        <form className="panel grid gap-3" onSubmit={submit(ask)}>
          <textarea name="question" aria-label="Question" rows={3} maxLength={2000} placeholder="Ask a question about the indexed PDFs…" required/>
          <button className="primary justify-self-end" disabled={!model||!active.length}>Ask question →</button>
        </form>
      </section></fieldset>
    </main>}</>
}
