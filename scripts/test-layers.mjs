// Test actual browser upload, array order and GPU readback using an offline context.
import {chromium} from 'playwright'
import {readFile} from 'node:fs/promises'
import {join} from 'node:path'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'

const dir=process.argv[2]
const {width,height,depth,layers_sha256}=JSON.parse(await readFile(join(dir,'report.json')))
const bytes=await readFile(join(dir,'layers.rgba'))
assert.equal(bytes.length,width*height*depth*4)
assert.equal(createHash('sha256').update(bytes).digest('hex'),layers_sha256)
const browser=await chromium.launch({channel:'chrome'})
try{
  const ctx=await browser.newContext({offline:true})
  const page=await ctx.newPage()
  const result=await page.evaluate(({width:w,height:h,depth:d,data})=>{
    const gl=document.createElement('canvas').getContext('webgl2')
    if(!gl)throw Error('WebGL2 unavailable')
    const pixels=Uint8Array.from(atob(data),c=>c.charCodeAt(0))
    const target=gl.TEXTURE_2D_ARRAY
    gl.bindTexture(target,gl.createTexture())
    gl.texParameteri(target,gl.TEXTURE_MIN_FILTER,gl.LINEAR)
    gl.texImage3D(target,0,gl.RGBA8,w,h,d,0,gl.RGBA,gl.UNSIGNED_BYTE,pixels)
    gl.bindFramebuffer(gl.FRAMEBUFFER,gl.createFramebuffer())
    const layer=new Uint8Array(w*h*4)
    for(let i=0;i<d;i++){
      gl.framebufferTextureLayer(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.getParameter(gl.TEXTURE_BINDING_2D_ARRAY),0,i)
      if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('Incomplete framebuffer')
      gl.readPixels(0,0,w,h,gl.RGBA,gl.UNSIGNED_BYTE,layer)
      if(gl.getError()!==gl.NO_ERROR || layer.some((b,j)=>b!==pixels[i*layer.length+j]))throw Error('Layer mismatch '+i)
    }
    return {verifiedLayers:d,bytes:pixels.length,maxLayers:gl.getParameter(gl.MAX_ARRAY_TEXTURE_LAYERS)}
  },{width,height,depth,data:bytes.toString('base64')})
  console.log(result)
}finally{await browser.close()}
