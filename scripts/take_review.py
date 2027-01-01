"""Offline review of short production takes. No server or model load."""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import av
import numpy as np
from PIL import Image, ImageDraw


def digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1048576), b''):
            h.update(block)
        return h.hexdigest()


def sound(path):
    with av.open(str(path)) as src:
        if not src.streams.audio:
            return None
        track = src.streams.audio[0]
        convert = av.AudioResampler(format='fltp', layout=track.layout, rate=track.rate)
        peak = squares = samples = 0
        for frame in src.decode(track):
            for chunk in convert.resample(frame):
                a = chunk.to_ndarray()
                peak = max(peak, float(np.abs(a).max()))
                squares += float(np.square(a).sum(dtype='float64'))
                samples += a.size
        return dict(rate=track.rate, channels=track.channels, peak=peak,
                    decoded_seconds=samples / (track.channels * track.rate),
                    rms=(squares / max(samples, 1)) ** .5)


def scan(path, picks=None):
    frames, pts, changes, images = [], [], [], {}
    with av.open(str(path)) as src:
        for i, frame in enumerate(src.decode(video=0)):
            if frame.time is None or (pts and frame.time <= pts[-1]):
                raise ValueError(f'Missing or unordered timestamps at frame {i}')
            pts.append(frame.time)
            if i == 0:
                size = [frame.width, frame.height]
            if size != [frame.width, frame.height]:
                raise ValueError('Variable resolution requires separate review')
            if picks is not None:
                if i in picks:
                    images[i] = frame.to_image()
                    images[i].thumbnail((318, 180))
                if i >= max(picks):
                    break
                continue
            tile = frame.reformat(width=96, height=54, format='rgb24').to_ndarray().astype('int16')
            if frames:
                changes.append(float(np.abs(tile - frames[-1]).mean()))
            frames = [frames[0] if frames else tile, tile]
    if picks is not None:
        return images
    if not frames:
        raise ValueError('No video frames')
    seam = float(np.abs(frames[0] - frames[-1]).mean())
    return dict(sha256=digest(path), size=size, frames=len(pts), pts=pts,
                seam_mae=seam, adjacent_mae=changes, audio=sound(path))


def atlas(path, out, cols, rows):
    with Image.open(path) as im:
        if im.mode != 'RGBA' or min(cols, rows) < 1 or im.width % cols or im.height % rows:
            raise ValueError('Expected an evenly divisible RGBA sheet')
        w, h = im.width // cols, im.height // rows
        layers = np.asarray(im).reshape(rows, h, cols, w, 4).transpose(0, 2, 1, 3, 4)
        layers = layers.reshape(rows * cols, h, w, 4)
        alpha = layers[:, :, :, 3]
        edge = np.maximum(alpha[:, [0, -1], :].max((1, 2)), alpha[:, :, [0, -1]].max((1, 2)))
        raw = out / 'layers.rgba'
        layers.tofile(raw)
        return dict(sha256=digest(path), layers_sha256=digest(raw), width=w, height=h,
                    depth=len(layers), order='row-major, top-left, straight RGBA8',
                    max_edge_alpha=edge.tolist(), empty=np.where(alpha.max((1, 2)) == 0)[0].tolist())


def review(args, out):
    paths = [args.input] + ([args.baseline] if args.baseline else [])
    takes = [scan(p) for p in paths]
    take = takes[0]
    n = take['frames']
    picks = sorted(set([0, n//4, n//2, 3*n//4, n-1, *args.frames]))
    if min(picks) < 0 or max(picks) >= n or len(picks) > 32:
        raise ValueError('Choose at most 32 in-range frame indices')
    if args.baseline:
        other = takes[1]
        if (other['size'] != take['size'] or other['frames'] != n or
                not np.allclose(other['pts'], take['pts'], atol=.0001, rtol=0)):
            raise ValueError('Different raster or presentation timeline. Align before comparing.')
    sheet = Image.new('RGB', (320 * len(paths), 206 * len(picks)), '#16191e')
    draw = ImageDraw.Draw(sheet)
    for col, path in enumerate(paths):
        images = scan(path, picks)
        for row, i in enumerate(picks):
            im = images[i]
            x, y = col * 320, row * 206
            sheet.paste(im, (x + (320-im.width)//2, y + (180-im.height)//2))
            label = 'baseline' if col else 'candidate'
            draw.text((x+6, y+182), f"{label}   #{i}   {take['pts'][i]:.5f}s")
        if col:
            take['thumbnail_mae'] = {i: float(np.abs(np.asarray(images[i], dtype='int16')
                                                  - np.asarray(first[i])).mean()) for i in picks}
        else:
            first = images
    sheet.save(out / 'review.png')
    if args.preview:
        subprocess.run(['ffmpeg', '-v', 'error', '-nostdin', '-n', '-i', str(args.input),
                        '-map', '0:v:0', '-an', '-vf', 'scale=min(960\\,iw):-2:force_divisible_by=2:force_original_aspect_ratio=decrease',
                        '-fps_mode', 'passthrough', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                        str(out / 'preview.mp4')], check=True)
        proxy = scan(out / 'preview.mp4')
        if (proxy['frames'] != n or proxy['audio'] is not None or
                not np.allclose(np.array(proxy['pts']) - proxy['pts'][0],
                                np.array(take['pts']) - take['pts'][0], atol=.001, rtol=0)):
            raise ValueError('Unexpected preview timeline or audio')
        take['preview'] = proxy
    return dict(takes=takes, sampled=picks,
                missing_sound=bool(args.require_audio and not (take['audio'] or {}).get('peak')))


def main(task):
    p = argparse.ArgumentParser(prog='atelier ' + task)
    p.add_argument('--input', type=Path, required=True)
    p.add_argument('--out', type=Path, required=True, help='fresh private directory')
    if task == 'layers':
        p.add_argument('--grid', type=int, nargs=2, default=[8, 8], metavar=('COLS','ROWS'))
    else:
        p.add_argument('--baseline', type=Path)
        p.add_argument('--frames', type=int, nargs='+', default=[])
        p.add_argument('--require-audio', action='store_true')
        p.add_argument('--preview', action='store_true', help='also encode a silent web copy')
    args = p.parse_args()
    start = time.monotonic()
    args.input = args.input.resolve(strict=True)
    if getattr(args, 'baseline', None):
        args.baseline = args.baseline.resolve(strict=True)
    args.out.mkdir(parents=True)
    result = atlas(args.input, args.out, *args.grid) if task == 'layers' else review(args, args.out)
    result.update(seconds=time.monotonic()-start, pyav=av.__version__)
    report = args.out / 'report.json'
    report.write_text(json.dumps(result, indent=2))
    print(report.resolve())
    if result.get('missing_sound'):
        raise SystemExit('Required audio absent or digitally silent')
