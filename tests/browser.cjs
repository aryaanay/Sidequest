const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const path=require('node:path')
const fixtures=[
 ['https://chatgpt.com','/c/parent','/','<div data-dil-response data-dil-message-id="m">BODY</div>','<button aria-label="Select ChatGPT model">GPT Test</button>','<div role="textbox" aria-label="Ask ChatGPT" contenteditable="true"></div>','aria-label="Send"'],
 ['https://claude.ai','/chat/parent','/new','<div data-testid="assistant-message"><div data-reply-words>BODY</div></div>','<button data-testid="model-selector-dropdown">Sonnet Test</button>','<div class="ProseMirror" contenteditable="true"></div>','aria-label="Send message"'],
 ['https://gemini.google.com','/app/parent','/app','<model-response>BODY</model-response>','<button aria-label="Open mode picker, currently Fast">Fast</button>','<rich-textarea><div contenteditable="true"></div><div contenteditable="true" class="ql-clipboard"></div></rich-textarea>','class="send-button"']
]
;(async()=>{
 const dir=path.resolve(process.env.SIDEQUEST_EXTENSION||'browser')
 const ctx=await chromium.launchPersistentContext('',{channel:'chromium',executablePath:process.env.SIDEQUEST_CHROMIUM,headless:true,args:['--proxy-server=http://127.0.0.1:1','--disable-extensions-except='+dir,'--load-extension='+dir]})
 try{
  for(const [base,parent,home,msg,model,editor,button] of fixtures){
   const p=await ctx.newPage()
   const reloadErrors=[]
   const recordError=text=>{
    if(/Extension context invalidated|Cannot read properties of undefined.*reading 'local'/i.test(text))reloadErrors.push(text)
   }
   p.on('pageerror',e=>recordError(e.message))
   p.on('console',m=>{if(m.type()==='error')recordError(m.text())})
   let mismatch=false
   await ctx.route('**/*',route=>{
    const url=new URL(route.request().url())
    if(url.origin!==base)return route.abort()
    const fresh=url.pathname===home
    const html='<style>body{padding:90px;font:20px Arial} [contenteditable]{min-height:32px}</style>'+
      '<script>window.addEventListener("keydown",e=>{if(e.key.length===1&&!e.altKey)document.querySelector("[contenteditable]").focus()},true)</script>'+
      (fresh&&mismatch?model.replace(/>[^<]+</,'>Different<'):model)+
      (fresh?'':msg.replace('BODY','The blue winged bird has a blue wing and a red tail.'))+
      editor+'<button id="go" '+button+'>Send</button>'+
      '<script>go.onclick=()=>{document.body.dataset.submitted=document.querySelector("[contenteditable]").innerText;history.pushState({},"","'+parent+'-side");document.body.insertAdjacentHTML("beforeend",'+JSON.stringify(msg.replace('BODY','Synthetic reply'))+')}</script>'
    if(base.includes('claude') && url.pathname===parent+'-side'){
     return route.fulfill({contentType:'text/html',body:model+'<div data-testid="user-message"></div>'+msg.replace('BODY','Synthetic reply')+'<script>document.body.dataset.submitted=document.querySelector("[data-testid=user-message]").innerText=sessionStorage.prompt</script>'})
    }
    route.fulfill({contentType:'text/html',body:base.includes('claude') ? html.replace('history.pushState','sessionStorage.prompt=document.body.dataset.submitted;location.replace("/chat/parent-side");return;history.pushState'):html})
   })
   if(base.includes('claude'))await p.setViewportSize({width:390,height:760})
   if(base.includes('gemini'))await p.emulateMedia({colorScheme:'dark'})
   await p.goto(base+parent)
   await p.waitForTimeout(550)
   await p.evaluate(()=>{
    const n=document.querySelector('[data-dil-response],[data-reply-words],model-response').firstChild
    const i=n.data.lastIndexOf('blue wing')
    getSelection().setBaseAndExtent(n,i,n,i+9)
   })
   await p.keyboard.press('Alt+Shift+Q')
   await p.waitForTimeout(300)
   assert.equal(await p.evaluate(()=>[...CSS.highlights.get('sidequest')][0].startOffset),27)
   if(process.env.CAPTURE)await p.screenshot({path:path.join(process.env.CAPTURE,new URL(base).hostname+'.png')})
   await p.keyboard.type('What colour is the tail?')
   assert.equal(await p.locator('[contenteditable]').first().innerText(),'')
   const tab=ctx.waitForEvent('page',{timeout:12000})
   await p.keyboard.press('Enter')
   if(process.env.CAPTURE)await p.screenshot({path:path.join(process.env.CAPTURE,'waiting.png')})
   const child=await tab
   // The fixture uses pushState. Wait for its submit handler, independent of load events.
   await child.locator('body[data-submitted]').waitFor({state:'attached',timeout:30000})
   assert.equal(child.url(),base+parent+'-side')
   const prompt=await child.locator('body').getAttribute('data-submitted')
   const payload=JSON.parse(prompt.slice(prompt.indexOf('{'),prompt.lastIndexOf('}')+1))
   assert.deepEqual(payload,{visibleChat:['The blue winged bird has a blue wing and a red tail.'],partialContext:false,passage:'blue wing',sideHistory:[]})
   assert(prompt.endsWith('Question: What colour is the tail?'))
   assert.equal(p.url(),base+parent)
   const worker=ctx.serviceWorkers()[0]
   const read=()=>worker.evaluate(async key=>(await chrome.storage.local.get(key))[key]?.[0],base+parent)
   for(let i=0;i<60 && !(await read())?.turns.length;i++)await p.waitForTimeout(300)
   assert.equal((await read()).turns.length,1)
   await p.reload()
   await p.waitForFunction(()=>CSS.highlights.has('sidequest'))
   assert.equal(await p.evaluate(()=>[...CSS.highlights.get('sidequest')][0].startOffset),27)
   assert.equal((await read()).turns[0].answer,'Synthetic reply')
   if(base.includes('gemini') && process.env.SIDEQUEST_TEST_RELOAD==='1'){
    const oldWorker=ctx.serviceWorkers()[0]
    await oldWorker.evaluate(()=>chrome.runtime.reload()).catch(error=>{
     if(!/closed|destroyed/i.test(error.message))throw error
    })
    await p.waitForFunction(()=>!CSS.highlights.has('sidequest'))
    assert.deepEqual(reloadErrors,[])
    console.log('Extension reload removed the stale highlight with no matching page errors')
    break
   }
   mismatch=true
   await p.evaluate(()=>{
    const r=[...CSS.highlights.get('sidequest')][0]
    getSelection().removeAllRanges();getSelection().addRange(r)
   })
   await p.keyboard.press('Alt+Shift+Q')
   await p.keyboard.type('Wrong model')
   const blocked=ctx.waitForEvent('page',{timeout:12000})
   await p.keyboard.press('Enter')
   const other=await blocked
   await p.waitForTimeout(1800)
   assert.equal(other.url(),base+home)
   assert.equal(await other.locator('body').getAttribute('data-submitted'),null)
   assert.equal((await read()).turns.length,1)
   const duplicate=await ctx.newPage()
   await duplicate.goto(base+parent)
   await duplicate.waitForFunction(()=>CSS.highlights.has('sidequest'))
   await duplicate.evaluate(()=>{
    const r=[...CSS.highlights.get('sidequest')][0]
    getSelection().removeAllRanges();getSelection().addRange(r)
   })
   await duplicate.keyboard.press('Alt+Shift+S')
   await worker.evaluate(key=>chrome.storage.local.set({[key]:[]}),base+parent)
   await duplicate.keyboard.type('z')
   await duplicate.waitForTimeout(450)
   assert.equal(await read(),undefined)
   await duplicate.close()
   await p.evaluate(()=>history.pushState({},'','/'))
   await p.waitForTimeout(500)
   assert.equal(await p.evaluate(()=>CSS.highlights.has('sidequest')),false)
   console.log(base,'PASS')
   await ctx.unrouteAll()
   await Promise.all([p.close(),child.close(),other.close()])
  }
 }finally{await ctx.close()}
})().catch(e=>{console.error(e.message,e.stack.split('\n')[1]);process.exitCode=1})


