'use strict'
importScripts('sites.js')
const jobs=new Map()
// Serialize edits and merge independent threads instead of overwriting a whole tab's snapshot.
let writes=Promise.resolve()
async function persist({key,item,remove,create}){
  const rows=(await chrome.storage.local.get(key))[key]||[]
  const index=rows.findIndex(r=>r.id===item.id)
  if(remove){
    if(index>=0)rows.splice(index,1)
  }else if(index<0){
    if(!create)return false
    rows.push(item)
  }
  else{
    const history=rows[index].turns
    if(history.length>item.turns.length || history.some((t,i)=>t.question!==item.turns[i].question || t.answer!==item.turns[i].answer))return false
    rows[index]=item
  }
  await chrome.storage.local.set({[key]:rows})
  return true
}
chrome.runtime.onMessage.addListener((msg,sender,respond)=>{
  if(!sender.tab || sender.frameId!==0)return
  const url=new URL(sender.url), site=sites[url.hostname]
  if(!site || url.protocol!=='https:')return
  const id=sender.tab.id
  if(msg.type==='save'||msg.type==='ask'){
    const key=new URL(msg.key)
    if(key.origin!==url.origin || !site.chat.test(key.pathname) || key.href!==key.origin+key.pathname)return
  }
  if(msg.type==='save'){
    writes=writes.then(()=>persist(msg)).catch(()=>false)
    writes.then(respond)
    return true
  }
  if(msg.type==='ask' && msg.model && msg.prompt?.length<=36000){
    if([...jobs.values()].some(j=>j.source===id)){respond({error:'A side question is already running.'});return}
    chrome.tabs.create({url:'about:blank',active:false}).then(tab=>{
      const job={source:id,key:msg.key,document:sender.documentId,origin:url.origin,respond,model:msg.model,prompt:msg.prompt}
      jobs.set(tab.id,job)
      chrome.tabs.update(tab.id,{url:url.origin+site.home}).catch(()=>finish(tab.id,{error:'Could not load provider.'}))
      job.timer=setTimeout(()=>finish(tab.id,{error:'Timed out. Check the provider tab before retrying.'}),120000)
    }).catch(()=>respond({error:'Could not open a separate tab.'}))
    return true
  }
  const job=jobs.get(id)
  if(!job || url.origin!==job.origin)return
  if(msg.type==='confirm' && job.claimed===sender.documentId){
    chrome.tabs.sendMessage(job.source,{type:'verify',key:job.key,model:job.model},{documentId:job.document})
      .then(ok=>respond(ok===true)).catch(()=>respond(false))
    return true
  }
  if(site.name==='Claude' && msg.type==='submitted' && job.claimed===sender.documentId){
    job.digest=msg.digest
    respond(true)
    return
  }
  if(msg.type==='pending'){respond(Boolean(job.digest));return}
  if(msg.type==='resume' && job.digest && site.chat.test(url.pathname) &&
     url.origin+url.pathname!==job.key && msg.digest===job.digest){
    job.claimed=sender.documentId
    delete job.digest
    respond({model:job.model,resume:true})
    return
  }
  if(msg.type==='ready' && !job.claimed && url.pathname===site.home){
    job.claimed=sender.documentId
    respond({model:job.model,prompt:job.prompt})
    delete job.prompt
  }else if(msg.type==='done' && job.claimed===sender.documentId){
    finish(id,{reply:msg.reply,error:msg.error})
  }
})
function finish(id,result){
  const job=jobs.get(id)
  if(!job)return
  jobs.delete(id)
  clearTimeout(job.timer)
  job.respond(result)
}
chrome.tabs.onRemoved.addListener(id=>finish(id,{error:'The provider tab closed before answering.'}))
