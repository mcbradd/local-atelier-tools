"""Local ComfyUI recipes. No network access beyond the loopback API."""
import argparse,json,time,uuid,urllib.request,urllib.error,pathlib,sys,os,shutil,subprocess
from pathlib import Path
ROOT=Path(os.environ.get("ATELIER_HOME",r"G:\Atelier"))
HERE=Path(__file__).resolve().parent
URL="http://127.0.0.1:8199/api/"
def call(url,data=None):
    req=urllib.request.Request(URL+url,None if data is None else json.dumps(data).encode(),headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=60) as r:return json.load(r)
    except urllib.error.HTTPError as exc:raise RuntimeError(exc.read().decode()[:3000]) from exc

def submit(graph,wait=True):
    t=time.monotonic()
    pid=call('prompt',{'prompt':graph,'client_id':str(uuid.uuid4())})['prompt_id']
    print('Queued',pid,flush=True)
    if not wait:return pid
    while time.monotonic()-t<3600:
        h=call('history/'+pid).get(pid)
        if h:
            if h['status']['status_str']!='success':
                raise RuntimeError(str([(v.get('node_type'),v.get('exception_message')) for k,v in h['status']['messages'] if k=='execution_error'])[:1800])
            files=[str(ROOT/'output'/f['subfolder']/f['filename']) for o in h['outputs'].values() for ff in o.values() if isinstance(ff,list) for f in ff if isinstance(f,dict) and 'filename' in f and f.get('type')=='output']
            print(json.dumps(dict(seconds=round(time.monotonic()-t,2),files=files)),flush=True)
            return files
        time.sleep(1)
    raise TimeoutError(pid)

def node(kind,**kw):return dict(class_type=kind,inputs=kw)
def sampler(model,pos,neg,latent,seed,steps=8,cfg=1.,name='euler',sched='simple'):
    return node('KSampler',model=model,positive=pos,negative=neg,latent_image=latent,seed=seed,steps=steps,cfg=cfg,sampler_name=name,scheduler=sched,denoise=1.)
def image(prompt,seed,w,h,prefix):
    return {
    '1':node('UNETLoader',unet_name='z_image_turbo_bf16.safetensors',weight_dtype='default'),
    '2':node('CLIPLoader',clip_name='qwen_3_4b.safetensors',type='lumina2',device='default'),
    '3':node('VAELoader',vae_name='ae.safetensors'),
    '4':node('CLIPTextEncode',text=prompt,clip=['2',0]),
    '5':node('ConditioningZeroOut',conditioning=['4',0]),
    '6':node('EmptySD3LatentImage',width=w,height=h,batch_size=1),
    '7':node('ModelSamplingAuraFlow',model=['1',0],shift=3.0),
    '8':sampler(['7',0],['4',0],['5',0],['6',0],seed,9,name='res_multistep'),
    '9':node('VAEDecode',samples=['8',0],vae=['3',0]),
    '10':node('SaveImage',images=['9',0],filename_prefix=prefix)}
def audio(prompt,seed,seconds,prefix,sfx=False):
    if sfx:
        return {
        '1':node('CheckpointLoaderSimple',ckpt_name='stable_audio_3_small_sfx.safetensors'),
        '2':node('CLIPLoader',clip_name='t5gemma_b_b_ul2.safetensors',type='stable_audio',device='default'),
        '3':node('CLIPTextEncode',clip=['2',0],text=prompt),
        '4':node('CLIPTextEncode',clip=['2',0],text=''),
        '5':node('EmptyLatentAudio',seconds=seconds,batch_size=1),
        '6':sampler(['1',0],['3',0],['4',0],['5',0],seed,8,name='lcm'),
        '7':node('VAEDecodeAudio',samples=['6',0],vae=['1',2]),
        '8':node('SaveAudio',audio=['7',0],filename_prefix=prefix)}
    return {
    '1':node('CheckpointLoaderSimple',ckpt_name='ace_step_1.5_turbo_aio.safetensors'),
    '2':node('TextEncodeAceStepAudio1.5',clip=['1',1],tags=prompt,lyrics='[Instrumental]',seed=seed,bpm=126,duration=seconds,timesignature='4',language='en',keyscale='D minor',generate_audio_codes=True,cfg_scale=2.,temperature=.85,top_p=.9,top_k=0,min_p=0.),
    '3':node('ModelSamplingAuraFlow',model=['1',0],shift=3.),
    '4':node('ConditioningZeroOut',conditioning=['2',0]),
    '5':node('EmptyAceStep1.5LatentAudio',seconds=seconds,batch_size=1),
    '6':sampler(['3',0],['2',0],['4',0],['5',0],seed),
    '7':node('VAEDecodeAudio',samples=['6',0],vae=['1',2]),
    '8':node('SaveAudio',audio=['7',0],filename_prefix=prefix)}

def mesh(source,seed,prefix,faces=55000,resolution=1024,pixal=False):
    """Reconstruct sparse geometry, predict surface attributes, then bake onto a simplified UV mesh."""
    g={
    '1':node('LoadImage',image=source),
    '2':node('LoadBackgroundRemovalModel',bg_removal_name='birefnet.safetensors'),
    '3':node('RemoveBackground',bg_removal_model=['2',0],image=['1',0]),
    '4':node('ImageCropToMask',images=['1',0],masks=['3',0],width=1024,height=1024,pad_factor=1.1,grow_mask=0,background='#000000'),
    '5':node('CLIPVisionLoader',clip_name='dino_v3_L_naf_fp32.safetensors'),
    '6':node('Trellis2Conditioning',clip_vision_model=['5',0],image=['4',0]),
    '7':node('UNETLoader',unet_name='trellis_2_int8_convrot.safetensors',weight_dtype='default'),
    '8':node('VAELoader',vae_name='trellis_2_shape_vae_bf16.safetensors'),
    '9':node('VAELoader',vae_name='trellis_2_texture_vae_bf16.safetensors'),
    '10':node('CFGOverride',model=['7',0],cfg=1.,start_percent=.667,end_percent=1.),
    '11':node('RescaleCFG',model=['10',0],multiplier=.7),
    '12':node('ModelSamplingSD3',model=['11',0],shift=5.),
    '13':node('EmptyTrellis2LatentStructure',batch_size=1),
    '14':sampler(['12',0],['6',0],['6',1],['13',0],seed,12,7.5,'euler','normal'),
    '15':node('VaeDecodeStructureTrellis2',samples=['14',0],vae=['8',0],resolution='32'),
    '16':node('Trellis2ShapeStage',positive=['6',0],negative=['6',1],voxel=['15',0]),
    '17':node('CFGOverride',model=['7',0],cfg=1.,start_percent=.769,end_percent=1.),
    '18':node('RescaleCFG',model=['17',0],multiplier=.5),
    '19':sampler(['18',0],['16',0],['16',1],['16',2],seed,16,7.5,'euler','normal'),
    '20':node('Trellis2UpsampleStage',positive=['16',0],negative=['16',1],shape_latent=['19',0],vae=['8',0],target_resolution=resolution),
    '21':sampler(['18',0],['20',0],['20',1],['20',2],seed,12,7.5),
    '22':node('VaeDecodeShapeTrellis',samples=['21',0],vae=['8',0]),
    '23':node('Trellis2TextureStage',positive=['20',0],negative=['20',1],shape_latent=['21',0]),
    '24':sampler(['7',0],['23',0],['23',1],['23',2],seed+1,12,1,'euler','normal'),
    '25':node('VaeDecodeTextureTrellis',samples=['24',0],vae=['9',0],shape_subdivides=['22',1]),
    '26':node('RemeshMesh',mesh=['22',0],resolution=512,sign_mode='solid',band=1.,project_back=0.,fix_poles=False,smooth_iters=4,drop_small_components=.01,precluster_max_verts=20000000,**{'sign_mode.fill':20.,'sign_mode.qef':False}),
    '27':node('DecimateMesh',mesh=['26',0],target_face_count=faces,placement_mode='midpoint'),
    '28':node('MeshSmoothNormals',mesh=['27',0],crease_angle=95.),
    '29':node('UnwrapMesh',mesh=['28',0],segmenter='pec',resolution=2048,padding=3,weld_distance=.0002),
    '30':node('BakeTextureFromVoxel',mesh=['29',0],voxel_colors=['25',0],reference_mesh=['22',0],texture_size=2048),
    '31':node('ApplyTextureToMesh',mesh=['29',0],base_color=['30',0],metallic=['30',1],roughness=['30',2]),
    '32':node('SaveGLB',mesh=['31',0],filename_prefix=prefix),
    '33':node('SaveImage',images=['4',0],filename_prefix=prefix+'-mask')}
    if pixal:
        g['7']['inputs']['unet_name']='pixal3d_int8_convrot.safetensors'
        g['34']=node('LoadMoGeModel',model_name='moge_2_vitl_normal_fp16.safetensors')
        g['35']=node('MoGeInference',moge_model=['34',0],image=['4',0],resolution_level=9,fov_x_degrees=0.,batch_size=4,apply_mask=True,force_projection=True,refine_steps=3)
        g['36']=node('MoGeGeometryToFOV',moge_geometry=['35',0],axis='horizontal',unit='degrees')
        g['6']=node('Pixal3DConditioning',clip_vision_model=['5',0],image=['4',0],camera_angle_x=['36',0])
    return g


def video(source,prompt,seed,prefix,w=832,h=480,frames=81):
    if (frames-1)%4:raise ValueError('Video length must be 4n+1 frames')
    g={
    '1':node('LoadImage',image=source),
    '2':node('CLIPLoader',clip_name='umt5_xxl_fp8_e4m3fn_scaled.safetensors',type='wan',device='default'),
    '3':node('VAELoader',vae_name='wan_2.1_vae.safetensors'),
    '4':node('CLIPTextEncode',text=prompt,clip=['2',0]),
    '5':node('CLIPTextEncode',text='camera wobble, distorted, smeared, duplicate, frozen, text, watermark, abrupt cuts',clip=['2',0]),
    '6':node('WanImageToVideo',positive=['4',0],negative=['5',0],vae=['3',0],width=w,height=h,length=frames,batch_size=1,start_image=['1',0]),
    '15':node('VAEDecode',samples=['14',0],vae=['3',0]),
    '16':node('CreateVideo',images=['15',0],fps=16.),
    '17':node('SaveVideo',video=['16',0],filename_prefix=prefix,format='auto',**{'format.codec':'auto'})}
    for i,phase in enumerate(('high','low')):
        k=7+4*i
        g[str(k)]=node('UNETLoader',unet_name=f'wan2.2_i2v_{phase}_noise_14B_fp8_scaled.safetensors',weight_dtype='default')
        g[str(k+1)]=node('LoraLoaderModelOnly',model=[str(k),0],lora_name=f'wan2.2_i2v_lightx2v_4steps_lora_v1_{phase}_noise.safetensors',strength_model=1.)
        g[str(k+2)]=node('ModelSamplingSD3',model=[str(k+1),0],shift=5.)
        g[str(k+3)]=node('KSamplerAdvanced',model=[str(k+2),0],positive=['6',0],negative=['6',1],latent_image=['10',0] if i else ['6',2],noise_seed=seed,steps=4,cfg=1.,sampler_name='euler',scheduler='simple',start_at_step=2*i,end_at_step=2*i+2,add_noise='disable' if i else 'enable',return_with_leftover_noise='disable' if i else 'enable')
    return g

def cutout(source,prefix):
    return {
        '1':node('LoadImage',image=source),
        '2':node('LoadBackgroundRemovalModel',bg_removal_name='birefnet.safetensors'),
        '3':node('RemoveBackground',bg_removal_model=['2',0],image=['1',0]),
        '4':node('InvertMask',mask=['3',0]),
        '5':node('JoinImageWithAlpha',image=['1',0],alpha=['4',0]),
        '6':node('SaveImage',images=['5',0],filename_prefix=prefix)}

def upscale(source,prefix):
    return {
    '1':node('LoadImage',image=source),
    '2':node('UpscaleModelLoader',model_name='RealESRGAN_x4plus.safetensors'),
    '3':node('ImageUpscaleWithModel',image=['1',0],upscale_model=['2',0]),
    '4':node('SaveImage',images=['3',0],filename_prefix=prefix)}

def edit(source,prompt,seed,prefix):
    g={
    '1':node('LoadImage',image=source),
    '2':node('UNETLoader',unet_name='qwen_image_edit_2511_fp8mixed.safetensors',weight_dtype='default'),
    '3':node('LoraLoaderModelOnly',model=['2',0],lora_name='Qwen-Image-Edit-2511-Lightning-4steps-V1.0-bf16.safetensors',strength_model=1.),
    '4':node('CLIPLoader',clip_name='qwen_2.5_vl_7b_fp8_scaled.safetensors',type='qwen_image',device='default'),
    '5':node('VAELoader',vae_name='qwen_image_vae.safetensors'),
    '6':node('FluxKontextImageScale',image=['1',0]),
    '7':node('VAEEncode',pixels=['6',0],vae=['5',0]),
    '8':node('ModelSamplingAuraFlow',model=['3',0],shift=3.1),
    '9':node('CFGNorm',model=['8',0],strength=1.,pre_cfg=False),
    '10':node('TextEncodeQwenImageEditPlus',image1=['6',0],vae=['5',0],clip=['4',0],prompt=prompt),
    '11':node('FluxKontextMultiReferenceLatentMethod',conditioning=['10',0],reference_latents_method='index_timestep_zero'),
    '12':node('ConditioningZeroOut',conditioning=['11',0]),
    '13':sampler(['9',0],['11',0],['12',0],['7',0],seed,4),
    '14':node('VAEDecode',samples=['13',0],vae=['5',0]),
    '15':node('SaveImage',images=['14',0],filename_prefix=prefix)}
    return g

def stage(file):
    import hashlib
    path=Path(file)
    if path.suffix.lower() not in ('.jpg','.jpeg','.png','.webp'):raise ValueError('Use a local JPEG, PNG or WebP')
    name=hashlib.sha256(path.read_bytes()).hexdigest()+path.suffix.lower()
    if not (ROOT/'input'/name).exists():shutil.copyfile(path,ROOT/'input'/name)
    return name

def main():
    if sys.argv[1:2] == ['agent']:
        sys.argv.pop(1)
        from scripts.local_agent import main as agent
        return agent()
    if sys.argv[1:2] == ['guide']:
        print((HERE/'agents/local-atelier/SKILL.md').read_text(encoding='utf8').replace(r'G:\Atelier',str(ROOT)))
        return
    if sys.argv[1:2] == ['principles']:
        sys.argv.pop(1)
        from scripts.principles import main as validate
        return validate()
    if sys.argv[1:2] == ['changes']:
        sys.argv.pop(1)
        from scripts.recipe_changes import main as compare
        return compare()
    if len(sys.argv) > 1 and sys.argv[1] in ('review', 'layers', 'player'):
        task = sys.argv.pop(1)
        if task == 'player':
            sys.exit(subprocess.call(['node', str(HERE/'scripts/player.mjs'), *sys.argv[1:]]))
        from scripts.take_review import main as inspect
        return inspect(task)
    import re
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('task',choices=['doctor','free','image','video','mesh','pixal','cutout','edit','upscale','sfx','music','material','vfx','guide','agent','changes','review','layers','player','principles'])
    parser.add_argument('--prompt')
    parser.add_argument('--input',type=Path)
    parser.add_argument('--seed',type=int,default=42)
    parser.add_argument('--name',help='Output stem, letters, digits, hyphens and underscores')
    parser.add_argument('--width',type=int)
    parser.add_argument('--height',type=int)
    parser.add_argument('--frames',type=int,default=81)
    parser.add_argument('--faces',type=int,default=55000)
    parser.add_argument('--seconds',type=float)
    parser.add_argument('--kind',choices=['salt','enamel','both'],default='both')
    parser.add_argument('--queue',action='store_true',help='Return job ID immediately')
    a=parser.parse_args()
    task=a.task
    tag=a.name or task
    if not re.fullmatch('[a-zA-Z0-9_-]{1,60}',tag):parser.error('Invalid name')
    if task in ['material','vfx']:
        tool='material.py' if task=='material' else 'discharge.py'
        out=ROOT/'output'/(tag+'-'+uuid.uuid4().hex[:8])
        extra=['--kind',a.kind] if task=='material' else []
        subprocess.run([str(ROOT/'env/Scripts/python.exe'),str(HERE/'scripts'/tool),str(out),'--seed',str(a.seed),*extra],check=True)
        print(out)
        return
    if task in ['video','mesh','pixal','cutout','upscale','edit'] and not a.input:parser.error('Supply --input <image>')
    if task in ['image','video','sfx','music','edit'] and not a.prompt:parser.error('Supply --prompt')
    if a.seconds is not None and not 1<=a.seconds<=(30 if task=='sfx' else 240):parser.error('Duration out of range')
    try:stats=call('system_stats')
    except urllib.error.URLError:
        subprocess.run(['pwsh','-NoProfile','-File',str(HERE/'scripts/start.ps1'),'-Root',str(ROOT),'-Library',os.getenv('ATELIER_LIBRARY',r'E:\AI\models')],check=True)
        stats=call('system_stats')
    if task=='doctor':
        info=call('object_info')
        checks={}
        for row in json.loads((HERE/'scripts/models.json').read_text(encoding='utf-8-sig')):
            path=ROOT/'models'/row['path']
            if not path.is_file() and row.get('library'):path=Path(os.getenv('ATELIER_LIBRARY',r'E:\AI\models'))/row['library']
            checks[row['id']]=path.is_file() and ('size' not in row or path.stat().st_size==row['size'])
        missing=sorted({v['class_type'] for p in (HERE/'workflows').glob('*.json') for v in json.loads(p.read_text()).values()}-set(info))
        print(json.dumps(dict(device=stats['devices'][0]['name'],version=stats['system'].get('comfyui_version'),model_sizes=checks,missing_nodes=missing,ffmpeg=shutil.which('ffmpeg')),indent=2))
        if not all(checks.values()) or missing or not shutil.which('ffmpeg'):sys.exit(1)
        return
    if task=='free':
        if any(call('queue').values()):sys.exit('Queue busy, leaving loaded models alone')
        req=urllib.request.Request(URL+'free',b'{"unload_models":true,"free_memory":true}',{'Content-Type':'application/json'})
        with urllib.request.urlopen(req,timeout=20) as r:print('Unload requested',r.status)
        return
    if task=='image':g=image(a.prompt,a.seed,a.width or 1344,a.height or 896,tag)
    if task=='video':g=video(stage(a.input),a.prompt,a.seed,tag,a.width or 960,a.height or 544,a.frames)
    if task in ['mesh','pixal']:g=mesh(stage(a.input),a.seed,tag,a.faces,pixal=task=='pixal')
    if task=='cutout':g=cutout(stage(a.input),tag)
    if task=='upscale':g=upscale(stage(a.input),tag)
    if task=='edit':g=edit(stage(a.input),a.prompt,a.seed,tag)
    if task in ['music','sfx']:g=audio(a.prompt,a.seed,a.seconds or (6 if task=='sfx' else 45),tag,task=='sfx')
    recipes=ROOT/'runs'
    recipes.mkdir(exist_ok=True)
    record=recipes/(tag+'-'+uuid.uuid4().hex+'.json')
    record.write_text(json.dumps(g,indent=2))
    print('Private recipe',record)
    submit(g,not a.queue)
if __name__=='__main__':main()
