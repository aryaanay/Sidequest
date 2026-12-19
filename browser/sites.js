'use strict'
const sites = {
  'chatgpt.com': {
    name:'ChatGPT', chat:/^\/c\/[\w-]+\/?$/, home:'/',
    messages:'[data-user-message-bubble],[data-dil-response],[data-message-author-role="user"],[data-message-author-role="assistant"]',
    answer:'[data-dil-response],[data-message-author-role="assistant"]',
    model:'button[aria-label="Select ChatGPT model"],[data-testid="model-switcher-dropdown-button"],button[aria-label*="Model selector"]',
    editor:'#prompt-textarea,[contenteditable="true"][aria-label="Ask ChatGPT"]',
    send:'[data-testid="send-button"],button[aria-label="Send"]',
    stop:'[data-testid="stop-button"],button[aria-label="Stop"]'
  },
  'claude.ai': {
    name:'Claude', chat:/^\/chat\/[\w-]+\/?$/, home:'/new',
    messages:'[data-testid="user-message"],[data-testid="assistant-message"] [data-reply-words],.font-claude-response',
    answer:'[data-testid="assistant-message"] [data-reply-words],.font-claude-response',
    model:'[data-testid="model-selector-dropdown"],button[aria-label*="Select model"]',
    editor:'[contenteditable="true"][data-testid="chat-input"],[contenteditable="true"].ProseMirror',
    send:'button[aria-label="Send message"]',
    stop:'button[aria-label*="Stop"],[data-is-streaming=true]'
  },
  'gemini.google.com': {
    name:'Gemini', chat:/^\/app\/[\w-]+\/?$/, home:'/app',
    messages:'user-query,model-response', answer:'model-response',
    model:'button[aria-label^="Open mode picker"],button.input-area-switch,button[data-test-id="bard-mode-menu-button"],button[aria-label*="model picker"]',
    editor:'rich-textarea [contenteditable="true"]:not(.ql-clipboard)',send:'button.send-button,button[aria-label="Send message"]',
    stop:'button[aria-label*="Stop"]'
  }
}
function visible(css,doc=document){
  return [...doc.querySelectorAll(css)].filter(e=>e.getClientRects().length && getComputedStyle(e).visibility!=='hidden')
}
function unique(css){
  const nodes=visible(css)
  return nodes.length===1?nodes[0]:null
}
function messageNodes(css){
  return visible(css).filter(node=>!node.querySelector(css))
}
function readModel(site){
  const node=unique(site.model)
  const label=node?.innerText.trim().replace(/\s+/g,' ')
  if(!label || node.disabled || label.length>80 || /^(chatgpt|claude|gemini|model|select model)$/i.test(label))return ''
  return label
}
