"""Regenerate neutral ComfyUI API graphs without models or source material."""
import json
from pathlib import Path
import atelier as api


def templates():
    prompt, source = '[YOUR PROMPT]', 'input.png'
    return {
        'image': api.image(prompt, 42, 1344, 896, 'image'),
        'video': api.video(source, prompt, 42, 'video', 960, 544),
        'edit': api.edit(source, prompt, 42, 'edit'),
        'cutout': api.cutout(source, 'cutout'),
        'upscale': api.upscale(source, 'upscale'),
        'mesh': api.mesh(source, 42, 'mesh'),
        'pixal': api.mesh(source, 42, 'pixal', pixal=True),
        'sfx': api.audio(prompt, 42, 6, 'sfx', sfx=True),
        'music': api.audio(prompt, 42, 45, 'music'),
    }


if __name__ == '__main__':
    for name, graph in templates().items():
        Path(__file__).with_name('workflows').joinpath(name + '.json').write_text(
            json.dumps(graph, indent=2) + '\n', encoding='utf8', newline='\n')
