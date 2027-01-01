// Project QA in a disposable Chrome profile. No access to personal tabs or cookies.
import {parseArgs} from 'node:util'
import {mkdir,writeFile} from 'node:fs/promises'
import {join} from 'node:path'
import assert from 'node:assert/strict'
import {chromium} from 'playwright'

const {values:a}=parseArgs({options:{
  url:{type:'string'}, out:{type:'string'}, video:{type:'string'},
  range:{type:'string'}, heading:{type:'string'}, help:{type:'boolean'}
}})
if(a.help){
  console.log('atelier player --url URL --out NEW_DIR [--video UNIQUE_CSS] [--range HORIZONTAL_RANGE_CSS] [--heading CSS]')
  process.exit()
}
assert(a.out && /^https?:$/.test(new URL(a.url).protocol))
await mkdir(a.out,{recursive:false})
const browser=await chromium.launch({channel:'chrome'})
const results=[]
try {
  for(const [width,height] of [[390,844],[844,390],[1440,900]]){
    const ctx=await browser.newContext({viewport:{width,height},hasTouch:true,isMobile:width<900})
    const page=await ctx.newPage()
    const r={width,height,errors:[],chrome:browser.version()}
    results.push(r)
    page.setDefaultTimeout(12000)
    page.on('pageerror',e=>r.errors.push(e.message))
    try{
      const response=await page.goto(a.url,{waitUntil:'load',timeout:60000})
      assert(response.ok(),String(response.status()))
      await page.evaluate(()=>document.fonts.ready)
      r.layout=await page.evaluate(()=>[innerWidth,document.documentElement.scrollWidth])
      await page.screenshot({path:join(a.out,width+'.png')})
      if(r.layout[1]>width+1)r.errors.push('horizontal overflow or missing viewport')
      if(a.heading){
        const el=page.locator(a.heading)
        const box=r.heading=await el.boundingBox()
        if(!box || box.y<0 || box.y+box.height>height || box.x<0 || box.x+box.width>width)
          r.errors.push('heading outside initial viewport')
      }
      if(a.video){
        const v=page.locator(a.video)
        await v.scrollIntoViewIfNeeded()
        r.video=await v.evaluate(async v=>{
          const limit=p=>Promise.race([p,new Promise((_,reject)=>setTimeout(()=>reject(Error('Video timeout')),12000))])
          const info={inline:v.playsInline,initialMute:v.muted}
          v.muted=true
          const frame=()=>limit(new Promise(resolve=>v.requestVideoFrameCallback((_,m)=>resolve(m.mediaTime))))
          await limit(v.play())
          info.start=await frame()
          info.next=await frame()
          v.pause()
          info.target=v.duration*.55
          info.seekable=Array.from({length:v.seekable.length},(_,i)=>[v.seekable.start(i),v.seekable.end(i)])
          await limit(new Promise(resolve=>{
            v.addEventListener('seeked',resolve,{once:true})
            v.currentTime=info.target
          }))
          await limit(v.play())
          info.afterSeek=await frame()
          v.pause()
          info.droppedFrames=v.getVideoPlaybackQuality().droppedVideoFrames
          return info
        })
        if(!(r.video.next>r.video.start && Math.abs(r.video.target-r.video.afterSeek)<.25))
          r.errors.push('stalled playback or seek outside 250 ms smoke tolerance, check seekable ranges and HTTP byte serving')
      }
      if(a.range){
        const slider=page.locator(a.range)
        await slider.evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
        const box=await slider.boundingBox()
        const cdp=await ctx.newCDPSession(page)
        const samples=r.drag=[]
        for(let i=0;i<=8;i++){
          const point={x:box.x+box.width*(.1+i*.1),y:box.y+box.height*.5}
          await cdp.send('Input.dispatchTouchEvent',{type:i?'touchMove':'touchStart',touchPoints:[point]})
          samples.push(await slider.evaluate(el=>new Promise(resolve=>requestAnimationFrame(()=>resolve(el.valueAsNumber)))))
        }
        await cdp.send('Input.dispatchTouchEvent',{type:'touchEnd',touchPoints:[]})
        const span=await slider.evaluate(el=>Number(el.max||100)-Number(el.min||0))
        if(!samples.every(Number.isFinite) || new Set(samples).size<4 || Math.abs(samples.at(-1)-samples[0])<span*.5)
          r.errors.push('continuous touch drag failed')
      }
    }catch(e){r.errors.push(e.message)}
    finally{await ctx.close()}
  }
}finally{
  await browser.close()
  await writeFile(join(a.out,'report.json'),JSON.stringify(results,null,2))
}
console.log(join(a.out,'report.json'))
if(results.some(r=>r.errors.length)){
  console.error(results.map(r=>r.errors))
  process.exitCode=1
}
