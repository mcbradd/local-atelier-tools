"""Build only named public files. Never traverse a workstation or publish a checkout."""
from html import escape
from pathlib import Path
import os
import shutil
import subprocess
from diagram import diagram

repo = 'https://github.com/mcbradd/local-atelier-tools'
sha = os.getenv('GITHUB_SHA') or subprocess.run(['git','rev-parse','--verify','HEAD'],text=True,capture_output=True).stdout.strip() or 'local'
dist = Path('dist')
dist.mkdir(exist_ok=True)
for filename in ['style.css','app.js','mark.svg']:
    shutil.copyfile(Path('site',filename),dist/filename)
for slug, family, weight in [('space','@fontsource-variable/space-grotesk','wght'),('mono','@fontsource/ibm-plex-mono','400')]:
    base=Path('node_modules',family)
    shutil.copyfile(base/'files'/f'{base.name}-latin-{weight}-normal.woff2',dist/(slug+'.woff2'))
    shutil.copyfile(base/'LICENSE',dist/(slug+'-license.txt'))
guide=Path('agents/local-atelier/SKILL.md').read_text(encoding='utf8')
(dist/'agent.md').write_text(guide.replace(r"'G:\Atelier\bin\atelier.cmd'",r'"$env:ATELIER_HOME\bin\atelier.cmd"').replace('Run PowerShell with','Set ATELIER_HOME to your registered installation folder. Run PowerShell with'),encoding='utf8',newline='\n')
(dist/'stack.svg').write_text(diagram(),encoding='utf8',newline='\n')
(dist/'revision.txt').write_text(sha+'\n',encoding='utf8',newline='\n')

commands={
    'System':[
        ('doctor','Check the GPU, model files, ComfyUI nodes and FFmpeg.',''),
        ('guide','Read the local agent instructions and usage examples.',''),
        ('agent','Ask a pinned local model for a code proposal or visual review.','--help'),
        ('free','Unload models when the queue is idle.','')],
    'Generate':[
        ('image','Generate a still image from text.','--prompt "YOUR PROMPT" --width 1024 --height 1024'),
        ('edit','Revise an image with a text instruction.','--input input.png --prompt "YOUR EDIT"'),
        ('upscale','Enlarge an image with 4× Real-ESRGAN.','--input input.png'),
        ('cutout','Remove the background and keep a transparent PNG.','--input input.png'),
        ('video','Animate a first frame with Wan 2.2.','--input input.png --prompt "YOUR MOTION" --frames 81'),
        ('mesh','Build a textured GLB with TRELLIS.2.','--input input.png --faces 55000'),
        ('pixal','Reconstruct a textured mesh with Pixal3D.','--input input.png --faces 42000'),
        ('material','Create tileable surface maps from a seed.','--kind enamel --seed 42'),
        ('vfx','Simulate particles and export a clip and sprite atlas.','--seed 42'),
        ('sfx','Synthesize an isolated sound effect.','--prompt "YOUR EFFECT" --seconds 5'),
        ('music','Generate an original instrumental track.','--prompt "YOUR DESCRIPTION" --seconds 45')],
    'Review':[
        ('principles','Check water, contact, lighting, effects and detail against scene limits.','contract.json evidence.json'),
        ('changes','Compare API graphs without printing prompt values.','--baseline before.json --input after.json --only seed'),
        ('review','Compare aligned takes and check for audible samples.','--baseline before.mp4 --input after.mp4 --require-audio --out proof'),
        ('layers','Extract RGBA texture layers from a sprite sheet.','--input sheet.png --grid 8 8 --out layers'),
        ('player','Check Chrome playback, touch and responsive layouts.','--url http://127.0.0.1:4175/ --out browser-proof')]
}

def snippet(value):
    return f'<div class="snip"><pre>{escape(value)}</pre><button aria-live="polite">Copy</button></div>'

quick=f"""git clone {repo}.git
cd local-atelier-tools
python atelier.py guide
python atelier.py changes --help"""
full=r"""$env:ATELIER_HOME = "$HOME\Atelier"
$env:ATELIER_LIBRARY = "$HOME\AI\models"
./scripts/setup.ps1 -Root $env:ATELIER_HOME -Library $env:ATELIER_LIBRARY
. "$env:ATELIER_HOME\env\Scripts\Activate.ps1"
python atelier.py doctor"""
rows=[]
for group,items in commands.items():
    for name,description,args in items:
        cmd=('python atelier.py '+name+' '+args).strip()
        graph=f'<a href="{repo}/blob/main/workflows/{name}.json">View API graph ↗</a>' if Path('workflows',name+'.json').exists() else ''
        rows.append(f'<details data-group="{group}"><summary><strong>{name}</strong><span>{description}</span><span class="category">{group}</span></summary><div class="example">{snippet(cmd)}{graph}</div></details>')
filters=''.join(f'<button data-group="{k}" aria-pressed="{str(k=="All").lower()}">{k}<span>{len(v)}</span></button>' for k,v in {'All':rows,**commands}.items())
html=Path('site/index.html').read_text(encoding='utf8')
for token,value in {'filters':filters,'commands':''.join(rows),'quick':snippet(quick),'full':snippet(full),'repo':repo,'sha':sha,'short':sha[:7]}.items():
    html=html.replace('@'+token,value)
(dist/'index.html').write_text(html,encoding='utf8',newline='\n')
expected={'index.html','style.css','app.js','mark.svg','agent.md','stack.svg','space.woff2','mono.woff2','space-license.txt','mono-license.txt','revision.txt'}
if {p.name for p in dist.iterdir()} != expected or any(p.is_symlink() or not p.is_file() for p in dist.iterdir()):
    raise ValueError('Unexpected files in dist. Inspect before publishing.')
print('Built',len(rows),'commands for',sha)
