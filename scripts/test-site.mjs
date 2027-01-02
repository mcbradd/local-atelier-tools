import {chromium} from 'playwright'
import {AxeBuilder} from '@axe-core/playwright'
import assert from 'node:assert/strict'
import {mkdir} from 'node:fs/promises'

const url=process.argv[2] || 'http://127.0.0.1:4175/'
const browser=await chromium.launch({channel:'chrome'})
const errors=[]
await mkdir('.local',{recursive:true})
try {
  for(const width of [1366,390,768,320]){
    const context=await browser.newContext({viewport:{width,height:850},hasTouch:width<900,isMobile:width<900,permissions:['clipboard-read','clipboard-write']})
    const page=await context.newPage()
    page.on('pageerror',e=>errors.push(e.message))
    page.on('response',r=>{if(r.url().startsWith(url)&&r.status()>=400)errors.push(r.url())})
    if(width===320) await page.route('https://api.github.com/**',r=>r.abort())
    await page.goto(url)
    await page.evaluate(()=>document.fonts.ready)
    await page.screenshot({path:'.local/'+width+'.png'})
    const fits=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'overflow '+width)
    await fits()
    assert.equal(await page.locator('details').count(),20)
    assert.equal(await page.locator('details').filter({hasText:'atelier.py agent --help'}).count(),1)
    const button=page.locator('button[data-group="Review"]')
    if(width<900) await button.tap()
    else await button.click()
    assert.equal(await page.locator('details:visible').count(),5)
    const principles=page.locator('details:visible').filter({hasText:'principles'})
    await principles.locator('summary').click()
    await principles.locator('button').click()
    assert.equal(await page.evaluate(()=>navigator.clipboard.readText()),'python atelier.py principles contract.json evidence.json')
    await fits()
    await page.keyboard.press('/')
    await page.keyboard.type('layers')
    assert.equal(await page.locator('details:visible').count(),1)
    await page.locator('summary:visible').click()
    await page.locator('details:visible button').click()
    assert.match(await page.evaluate(()=>navigator.clipboard.readText()),/atelier.py layers/)
    await fits()
    await page.locator('input').fill('noresults')
    await page.locator('#empty button').click()
    assert.equal(await page.locator('details:visible').count(),20)
    await page.locator('.primary').click()
    assert.equal(new URL(page.url()).hash,'#setup')
    await page.locator('nav a[href="#team"]').click()
    await fits()
    if(width===320) assert.match(await page.locator('#issues').innerText(),/Browse ready/)
    if(width===1366 || width===390){
      const {violations}=await new AxeBuilder({page}).analyze()
      assert.deepEqual(violations.map(v=>[v.id,v.nodes[0].target,v.nodes[0].failureSummary]),[])
    }
    await context.close()
    console.log(width,'passed')
  }
  assert.deepEqual(errors,[])
} finally {await browser.close()}
