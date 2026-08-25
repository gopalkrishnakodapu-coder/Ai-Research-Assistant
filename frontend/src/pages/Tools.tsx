import { useEffect, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import { PapersAPI, ResearchAPI, SummarizeAPI, CompareAPI, CitationsAPI, GapsAPI, Paper } from '../services/api'

export default function Tools() {
  const [papers,setPapers]=useState<Paper[]>([]); const [paper,setPaper]=useState(''); const [paperB,setPaperB]=useState('')
  const [mode,setMode]=useState('abstract'); const [result,setResult]=useState(''); const [busy,setBusy]=useState(false); const [tab,setTab]=useState('summarize')
  const [quiz,setQuiz]=useState<any[]>([]); const [map,setMap]=useState<any>(null); const [task,setTask]=useState('Write a research proposal based on these papers');
  useEffect(()=>{ PapersAPI.list().then(r=>setPapers(r.data.filter(p=>p.status==='ready'))) },[])
  const run=async()=>{if(!paper)return;setBusy(true);setResult('');setQuiz([]);setMap(null);try{
    if(tab==='summarize'){setResult((await SummarizeAPI.run(paper,mode)).data.content)}
    if(tab==='gaps'){const r=await GapsAPI.find(paper);setResult(Object.entries(r.data).map(([k,v])=>`### ${k.replaceAll('_',' ')}\n${(v as string[]).map(x=>`- ${x}`).join('\n')}`).join('\n\n'))}
    if(tab==='citations'){const r=await CitationsAPI.generate(paper,['apa','ieee','mla','chicago','bibtex']);setResult(Object.entries(r.data.citations).map(([k,v])=>`### ${k.toUpperCase()}\n${v}`).join('\n\n'))}
    if(tab==='quiz'){setQuiz((await ResearchAPI.quiz(paper,10,'mixed')).data.questions)}
    if(tab==='mindmap'){setMap((await ResearchAPI.mindmap(paper)).data)}
    if(tab==='write'){setResult((await ResearchAPI.write(paper?[paper]:[],task)).data.content)}
  }catch(e:any){setResult(e?.response?.data?.detail||'Request failed')}finally{setBusy(false)}}
  const compare=async()=>{if(!paper||!paperB)return;setBusy(true);try{const r=await CompareAPI.run(paper,paperB);setResult(`${Object.entries(r.data.table).map(([k,v]:any)=>`### ${k}\n**A:** ${v.paper_a}\n\n**B:** ${v.paper_b}`).join('\n\n')}\n\n${r.data.narrative}`)}catch(e:any){setResult(e?.response?.data?.detail||'Request failed')}finally{setBusy(false)}}
  const tabs=['summarize','compare','citations','gaps','quiz','mindmap','write']
  return <div className="p-8 max-w-6xl mx-auto"><h1 className="text-2xl font-semibold mb-1">Research tools</h1><p className="text-sm text-gray-500 mb-5">Turn your uploaded papers into summaries, comparisons, quizzes, maps and academic drafts.</p>
    <div className="flex flex-wrap gap-2 mb-5">{tabs.map(t=><button key={t} onClick={()=>{setTab(t);setResult('');setQuiz([]);setMap(null)}} className={`px-3 py-2 rounded-lg text-sm capitalize ${tab===t?'bg-brand-600 text-white':'border border-gray-300 dark:border-gray-700'}`}>{t}</button>)}</div>
    <div className="grid md:grid-cols-2 gap-3 mb-4">
      <select value={paper} onChange={e=>setPaper(e.target.value)} className="border rounded-lg px-3 py-2 bg-white dark:bg-gray-900"><option value="">Select paper</option>{papers.map(p=><option key={p.id} value={p.id}>{p.title}</option>)}</select>
      {tab==='compare'&&<select value={paperB} onChange={e=>setPaperB(e.target.value)} className="border rounded-lg px-3 py-2 bg-white dark:bg-gray-900"><option value="">Select second paper</option>{papers.filter(p=>p.id!==paper).map(p=><option key={p.id} value={p.id}>{p.title}</option>)}</select>}
    </div>
    {tab==='summarize'&&<select value={mode} onChange={e=>setMode(e.target.value)} className="border rounded-lg px-3 py-2 mb-4 bg-white dark:bg-gray-900"><option value="one_sentence">One sentence</option><option value="abstract">Abstract</option><option value="technical">Technical</option><option value="beginner">Beginner</option><option value="section_wise">Section-wise</option></select>}
    {tab==='write'&&<textarea value={task} onChange={e=>setTask(e.target.value)} className="w-full border rounded-lg p-3 mb-4 h-28" placeholder="What should the AI write?"/>}
    <button onClick={tab==='compare'?compare:run} disabled={busy||!paper||(tab==='compare'&&!paperB)} className="bg-brand-600 text-white px-5 py-2 rounded-lg disabled:opacity-50">{busy?'Working...':'Run'}</button>
    <div className="mt-6 bg-white dark:bg-gray-900 border rounded-xl p-5 min-h-48">
      {quiz.length>0?<div className="space-y-5">{quiz.map((q,i)=><div key={i}><b>{i+1}. {q.question}</b><ol className="list-[upper-alpha] ml-6 mt-2">{q.options.map((o:string,j:number)=><li key={j}>{o}</li>)}</ol><div className="text-xs text-gray-500 mt-2">Answer: {q.answer} — {q.explanation}</div></div>)}</div>:map?<pre className="text-sm whitespace-pre-wrap">{JSON.stringify(map,null,2)}</pre>:result?<ReactMarkdown>{result}</ReactMarkdown>:<p className="text-sm text-gray-400">Your result will appear here.</p>}
    </div>
  </div>
}
