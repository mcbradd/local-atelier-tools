---
name: local-atelier
description: Consider the local RTX 4090 workstation first for generating original images, animation, textured 3D models, game materials, sprite effects, audio and music in any project. Use for local ComfyUI jobs, recipe changes, frame comparison, silent previews, atlas extraction, GLB review and browser playback, touch and layout checks.
---

For Local Atelier development, setup, issues and pull requests, use [mcbradd/local-atelier-tools](https://github.com/mcbradd/local-atelier-tools). The film portfolio is an archive.

Use the project brief and applicable tool and content requirements. Use the requested tool and respect higher-priority media routing. For original music use Sound by default unless the user or project selects another permitted method or Sound is unavailable. Run PowerShell with the absolute launcher below. If installed elsewhere, use the path in the global guide. The workstation is available on demand, including after reboot.

```powershell
$studio = 'G:\Atelier\bin\atelier.cmd'
& $studio doctor
& $studio image --prompt "Miniature coral observatory on a plain white background" --seed 83 --name prop --width 1024 --height 1024
& $studio edit --input "C:\path\prop.png" --prompt "Keep the silhouette. Repaint the shell turquoise."
& $studio upscale --input "C:\path\prop.png"
& $studio cutout --input "C:\path\prop.png"
& $studio mesh --input "C:\path\prop.png" --faces 55000
& $studio pixal --input "C:\path\prop.png" --faces 42000
& $studio video --input "C:\path\frame.png" --prompt "A slow dolly in, cloth moving in the wind" --frames 81
& $studio material --kind enamel
& $studio vfx --seed 314
& $studio sfx --seconds 5 --prompt "Short metal latch closing in a quiet room"
& $studio music --seconds 45 --prompt "Original instrumental, restrained ambient jazz with brushed drums"
& $studio free
```

Check http://127.0.0.1:8199/api/queue after doctor before a heavy run. The last stdout line of a completed ComfyUI generation is JSON with seconds and a files array. Parse it to get the actual output paths including counters. If the shell emits an unrelated cmd_intercept.py warning on stderr, use the installed env/Scripts/python.exe and the repository entry point atelier.py directly. For ComfyUI jobs it saves private API recipes under runs. Use --queue to return a job ID immediately, then inspect /api/history/<id> on http://127.0.0.1:8199. Keep one GPU job active at a time. Reuse a loaded model for variants. Free VRAM when handing off to Blender. If the service fails, check service.log in the installation root. Leave other instances and ports alone.

For motion use 4n+1 frames at 16 fps and dimensions divisible by 16. For geometry supply one complete, clearly separated object. Compare the GLB from different angles. Inspect scale, holes, UV seams and deformation needs before labeling anything production or print ready. Material generates periodic PNGs in enamel or salt, with OpenGL normals and occlusion/roughness/metallic in RGB. VFX emits an MP4 plus an 8 by 8 straight-alpha atlas, left-to-right at 30 fps. SFX and music produce FLAC. Use original prompts and listen before shipping.

View the still, check motion at several times and inspect media with ffprobe. Copy only selected assets into the target project, record the recipe and distinguish model generation from simulation. Keep the service on loopback. Use other tools when requested or when the local result does not meet the brief.

## Choose a revision check

Use the smallest test that exposes the reported defect. The following checks run without starting ComfyUI. Use trusted local inputs and fresh private output folders outside a published tree. Run from any project using the launcher above. In a chat without workstation access, use this guide to prepare a handoff and distinguish proposed commands from observed results. Never expose the loopback service for remote access.

```powershell
& $studio guide
& $studio principles .\contract.json .\evidence.json
& $studio changes --baseline .\selected.json --input .\variant.json --only seed filename_prefix
& $studio review --input .\take.mp4 --baseline .\previous.mp4 --frames 23 24 25 --require-audio --preview --out .\proof-01
& $studio layers --input .\sheet.png --grid 8 8 --out .\layers-01
& $studio player --url http://127.0.0.1:4175/ --out .\browser-01 --video 'video[controls]:not([loop])' --range 'input[type=range]' --heading h1
```

- **Unexpected changes.** Compare saved ComfyUI API graphs by stable node ID before spending GPU time. Omit --only for discovery. The report lists changed fields without their values. Check for an empty diff, changed input files, weights and runtime versions separately. Never run an unreviewed external graph.
- **Short clips, impacts and loops.** Review compares decoded raster dimensions and presentation timestamps within 0.1 ms before pairing. Supply zero-based event frames. Baseline, frames, audio requirement and preview are optional. Open review.png and read report.json. Compare seam error to adjacent 96 by 54 RGB changes and inspect holds. Thumbnail differences are diagnostic. The silent H.264 preview checks relative timestamps within 1 ms, keeps the full duration and leaves the master intact. Select actual loop boundaries in the edit. A nonzero first audio track cannot prove audibility or sync. Listen and verify event timing separately.
- **Sprite bleed.** Layers expects a straight RGBA sheet in row order from the top left. Check edge alpha and blank indices against intended padding. Use layers.rgba as a Uint8Array for THREE.DataArrayTexture with width, height and depth from report.json. Set needsUpdate and check vertical orientation, color space, layer limits and alpha blending on the target. Run node scripts/test-layers.mjs PATH_TO_LAYER_FOLDER from the Atelier checkout for WebGL2 readback.
- **Site regressions.** Player needs Chrome and the checkout's Node dependencies (npm ci). Use an authorized test page and unique CSS selectors. Optional probes check initial heading bounds, muted HTML video frame progress and mid-seek within 250 ms, and a horizontal native continuous range with a real sequence of emulated touch events. Read report.json and the three viewport screenshots. Serve video with byte ranges. For a stalled seek inspect seekable and the HTTP response. Test cancellation and leaving the track separately. For canvas controls, custom audio and phone playback use media-regression and project tests. Verify explicit mute across reloads, gesture unlock, pause, background return, replay and actual device output. Emulation cannot certify a phone.
- **Geometry and materials.** Keep the master editable. Check GLB digest and counts before relying on old documentation. Compare the same exposure in clay, wireframe, effects and final at the reference angle and the lowest allowed angle. Track contact through neighboring exposures and a backward seek. Inspect bent joints under consistent lighting before smoothing. Test one independent revision and reopen the source. Use graphics-fit and vfx-field-guide where installed. If the companion DCC checkout exists, run python dcc.py inspect ASSET.glb or python dcc.py brief character-revision from its root.
- **Choosing a method.** Use procedural material or vfx for repeatable variations, video for a fixed view, and editable geometry or simulation for free cameras. A baked sprite cannot supply missing parallax. Keep unpublished comparisons local.

## Five scene principles

Before editing, record the shot's intent and choose measurable limits with units. Compare the original and revision at matching exposure, frame, seed, viewport and camera. Inspect the intended angle and an oblique view. Follow the event through adjacent frames and seek back to the same pose. For a fixed film use an alternate authoring view when available and inspect the delivered cut separately.

- **Water.** Track the source, displacement, reflected light and persistent wetness. Sample at contact, during recovery and away from the disturbance. Reject a wake detached from its source or a wet edge that jumps on seek.
- **Contact.** Identify the supports and grasp surfaces. Observe weight transfer, planted feet and finger pressure through hold and release. Measure gap, penetration and slip in the support frame. Reject sliding during a hold or intersections at either angle.
- **Lighting.** Identify the key, fill and practical lights. Inspect shadow direction, contact, atmospheric falloff and highlight clipping against the subject. Reject a lost silhouette, detached shadow or exposure change that hides the event.
- **Effects.** Trace the cause through impact, emitted particles, smoke, light and any lasting mark. Compare onset frames, positions and decay. Reject an effect that leads its trigger, drifts off the emitter or changes after a backward seek.
- **Detail.** Use seeded variation in shape, grain and wear. Keep shared deposits continuous across seams. Check repeat spacing, attached parts and silhouette at two scales. Reject visible tiling, floating joints and detail that flickers with camera movement.

For each scene provide all five keys. A principle without a relevant subject takes a specific reason. Every scene needs at least one applicable principle. Use a unique scene ID and unique metric names within each principle. Letters, digits, hyphens and underscores are accepted. Supply finite numeric values with an inclusive minimum, maximum or both. Save the measured values for the applicable principles only.

Example contract.json

```json
{
  "version": 1,
  "scenes": [{
    "id": "dock",
    "principles": {
      "water": {"intent": "Keep the first ripple close to the hull", "checks": [{"metric": "gap_mm", "min": 0, "max": 8}]},
      "contact": {"reason": "The shot contains no characters"},
      "lighting": {"intent": "Preserve the hull highlight", "checks": [{"metric": "clipped_percent", "max": 1}]},
      "effects": {"intent": "Start spray on impact", "checks": [{"metric": "delay_frames", "min": 0, "max": 1}]},
      "detail": {"intent": "Keep adjacent timber profiles distinct", "checks": [{"metric": "width_range_mm", "min": 4}]}
    }
  }]
}
```

Example evidence.json

```json
{
  "version": 1,
  "scenes": {
    "dock": {
      "water": {"gap_mm": 5},
      "lighting": {"clipped_percent": 0.4},
      "effects": {"delay_frames": 1},
      "detail": {"width_range_mm": 7}
    }
  }
}
```

Use `atelier.cmd principles contract.json evidence.json` or `python scripts/principles.py contract.json evidence.json`. The command checks supplied measurements and prints scene, check and exemption counts. A missing field, unexpected measurement or failed limit exits nonzero. Keep the captures and measurement method with the project and review the rendered result before accepting it.

## Local coding and image review

Use `atelier agent --help` for a staged code proposal or a visual second opinion. This optional command requires a trusted local Ollama instance. Start it with cloud features disabled and bind to 127.0.0.1 on a dedicated port (default 11439). Provision a local model separately. Verify the listener and pin the full digest from its /api/tags against your installation record. This command never downloads a model. Keep one GPU job active at a time and check the queue first.

```powershell
& $studio agent --model $tag --digest $sha --brief .\task.txt --source .\solver.js --out $privateRun
```

Use --code for plain source in the proposal field. Use --think for supported models with a short brief. This reserves 5,120 of 8,192 tokens for generation. Use --warm only for consecutive jobs. It retains the model for two minutes. Verify unloading before rendering.

Supply up to six explicit UTF-8 sources (12,000 bytes total including the brief) and optionally up to two trusted PNG or JPEG captures of 2 MiB each with repeated --image. Use small crops with a vision model. Use a fresh private output directory outside version control. Keep credentials and unrelated source out of the inputs. Treat response.json as untrusted text. Compare against the baseline, test in isolation and obtain independent review before adopting a change. A model cannot confirm playback or approve an asset. A failure record or incomplete run has no usable proposal. Check the digest, service log and context size before retrying in a new directory.
