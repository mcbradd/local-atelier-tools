const input = document.querySelector('input')
const filters = document.querySelector('.filters')
const rows = [...document.querySelectorAll('details')]
const empty = document.querySelector('#empty')
function filter(group) {
  for (const button of filters.children) button.setAttribute('aria-pressed',button.dataset.group===group)
  const term = input.value.trim().toLowerCase()
  for (const row of rows) {
    row.hidden = (group !== 'All' && row.dataset.group !== group) || !row.textContent.toLowerCase().includes(term)
  }
  empty.hidden = rows.some(row=>!row.hidden)
}
filters.onclick = e => {
  const button = e.target.closest('button')
  if (button) filter(button.dataset.group)
}
input.oninput = () => filter(filters.querySelector('[aria-pressed=true]').dataset.group)
empty.querySelector('button').onclick = () => { input.value=''; filter('All'); input.focus() }
document.addEventListener('keydown', e => {
  if (e.key==='/' && !e.ctrlKey && !e.metaKey && !e.altKey && e.target!==input) {
    e.preventDefault()
    input.focus()
  }
})
for (const button of document.querySelectorAll('.snip button')) {
  button.onclick = async () => {
    const code = button.previousElementSibling
    try {
      await navigator.clipboard.writeText(code.textContent)
      button.textContent='Copied'
    } catch {
      const range = document.createRange()
      range.selectNodeContents(code)
      getSelection().removeAllRanges()
      getSelection().addRange(range)
      button.textContent='Selected'
    }
    setTimeout(()=>button.textContent='Copy',2000)
  }
}
async function queue() {
  const response = await fetch('https://api.github.com/repos/mcbradd/local-atelier-tools/issues?state=open&per_page=20',{credentials:'omit',referrerPolicy:'no-referrer'})
  if (!response.ok) return
  const issues = (await response.json()).filter(i=>!i.pull_request && Number.isInteger(i.number)).slice(0,5)
  if (!issues.length) return
  document.querySelector('#issues').replaceChildren(...issues.map(issue=>{
    const a=document.createElement('a')
    a.href='https://github.com/mcbradd/local-atelier-tools/issues/'+issue.number
    const status=issue.labels.find(l=>['ready','active','review','blocked'].includes(l.name))?.name || 'triage'
    a.textContent='#'+issue.number+' · '+issue.title+' — '+status+(issue.assignees.length?' · @'+issue.assignees[0].login:'')
    return a
  }))
}
const observer=new IntersectionObserver(entries=>{
  if(entries.some(entry=>entry.isIntersecting)){
    observer.disconnect()
    queue().catch(()=>{}) // Keep the direct GitHub link when offline or rate limited.
  }
})
observer.observe(document.querySelector('#team'))
