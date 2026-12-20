const { chromium } = require('playwright')
const path = require('node:path')
const fs = require('node:fs')
const assert = require('node:assert/strict')

;(async()=>{
 const dir=path.resolve(process.env.SIDEQUEST_EXTENSION||'browser')
 const ctx=await chromium.launchPersistentContext('',{
   channel:'chromium',executablePath:process.env.SIDEQUEST_CHROMIUM,headless:true,
   viewport:{width:1280,height:800},colorScheme:'dark',reducedMotion:'reduce',
   args:['--proxy-server=http://127.0.0.1:1','--disable-extensions-except='+dir,'--load-extension='+dir]
 })
 try{
  const page=await ctx.newPage()
  const base='https://chatgpt.com'
  const quote='the tide is still falling'
  const answer='Check the tide table before you leave. Start as the water recedes so you have more time to explore before it comes back in.'
  const question='How do I know when to go?'
  const icon='data:image/png;base64,'+fs.readFileSync(path.join(dir,'icon128.png')).toString('base64')
  const css='<style>*{box-sizing:border-box}body{margin:0;background:#191917;color:#f7f1e6;font:19px/1.58 system-ui}main{padding:0 92px}header{height:100px;border-bottom:1px solid #393934;display:flex;align-items:center;gap:16px}header img{width:58px}strong{font-size:22px}small{font:13px monospace;color:#eac984;letter-spacing:1.6px}button{margin-left:auto;background:#262620;border:1px solid #474539;color:#ebe4d6;font:15px system-ui;padding:10px 20px;border-radius:30px}h1{font:54px Georgia;margin:40px 0 32px;letter-spacing:-1px}article{width:585px}p{margin:7px 0 26px}aside{margin:26px 0;background:#282825;border-radius:18px;padding:18px 24px;color:#eee9de;width:fit-content}footer{border-top:1px solid #393934;padding-top:20px;font:14px system-ui;color:#bdb7a7;margin-top:38px}[contenteditable]{min-height:40px}</style>'
  await ctx.route('**/*',route=>{
   const url=new URL(route.request().url())
   if(url.origin!==base)return route.abort()
   const model='<button aria-label="Select ChatGPT model">GPT · Sample</button>'
   const parent='<header><img src="'+icon+'"><strong>Sidequest</strong><small> / SAMPLE CONVERSATION</small>'+model+'</header><h1>One morning on the coast</h1><article><small>YOU</small><aside data-user-message-bubble>I have three hours at the beach. Where should I start?</aside><small>ASSISTANT</small><div data-dil-response data-dil-message-id="one"><p>Start at the lookout and follow the marked path down to the beach. Visit the tide pools while <span>'+quote+'</span>.</p><p>Watch for tiny hermit crabs moving between the rocks. Leave the shells and sea stars where you find them.</p><p>Finish with coffee on the pier before you head home.</p></div></article><footer>Alt + Shift + S &nbsp; / &nbsp; Ask about a selection</footer>'
   const child=model+'<div aria-label="Ask ChatGPT" contenteditable="true"></div><button aria-label="Send" onclick="history.pushState({},\'\',\'/c/answer\');document.querySelector(\'article\').innerHTML=\'<div data-dil-response>'+answer+'</div>\'">Send</button><article></article>'
   route.fulfill({contentType:'text/html; charset=utf-8',body:css+'<main>'+(url.pathname==='/'?child:parent)+'</main>'})
  })
  await page.goto(base+'/c/sample')
  await page.waitForTimeout(600)
  await page.evaluate(()=>getSelection().selectAllChildren(document.querySelector('span')))
  await page.keyboard.press('Alt+Shift+S')
  await page.waitForFunction(()=>CSS.highlights.has('sidequest'))
  await page.keyboard.type(question)
  await page.keyboard.press('Enter')
  const worker=ctx.serviceWorkers()[0]
  let reply
  for(let i=0;i<40&&!reply;i++){
   await page.waitForTimeout(500)
   reply=await worker.evaluate(async key=>(await chrome.storage.local.get(key))[key]?.[0]?.turns?.[0]?.answer,page.url())
  }
  assert.equal(reply,answer)
  await page.waitForTimeout(450)
  // Move the live popup to the clear area beside the sample transcript.
  const pos=await page.evaluate(()=>document.body.lastElementChild.getBoundingClientRect().toJSON())
  assert.equal(pos.width,380)
  await page.mouse.move(pos.x+160,pos.y+32)
  await page.mouse.down()
  await page.mouse.move(918,203,{steps:12})
  await page.mouse.up()
  const moved=await page.evaluate(()=>document.body.lastElementChild.getBoundingClientRect().toJSON())
  assert(Math.abs(moved.x-758)<5 && Math.abs(moved.y-171)<5)
  await page.screenshot({path:'docs/store/sidequest.png'})
  const promo=await ctx.newPage()
  await promo.setViewportSize({width:440,height:280})
  await promo.setContent('<style>body{margin:0;background:radial-gradient(circle at 80% 0,#4b371c,#141311 62%);color:#fff3dd;padding:30px;font:23px system-ui}img{width:62px;vertical-align:middle}h1{font:49px/1 Georgia;margin:18px 0;letter-spacing:-2px}span{color:#ffcc74}</style><img src="'+icon+'"> Sidequest<h1>Ask right here.<br><span>Keep your place.</span></h1>')
  await promo.screenshot({path:'docs/store/tile.png'})
 }finally{await ctx.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
