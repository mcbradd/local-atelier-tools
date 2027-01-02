# Local Atelier

[Command library](https://mcbradd.github.io/local-atelier-tools/) · [Join development](CONTRIBUTING.md) · [Ready tasks](https://github.com/mcbradd/local-atelier-tools/issues?q=is%3Aissue+is%3Aopen+label%3Aready) · [Builds](https://github.com/mcbradd/local-atelier-tools/actions)

Local Atelier is a workstation CLI for artists, developers and agents. Run ComfyUI jobs, compare graph revisions, inspect media and exercise browser controls. This repository distributes tooling, neutral API templates and tests. Projects keep their own inputs, prompts, weights, results and releases.

## Moving from the film repository

[mcbradd/local-atelier-tools](https://github.com/mcbradd/local-atelier-tools) is the official development home for Local Atelier. Open issues and pull requests here. The [film archive](https://mcbradd.github.io/local-atelier/) retains the original productions, edit kits and project-specific graphs. The CLI and shared scripts match the [source snapshot](https://github.com/mcbradd/local-atelier/tree/6a82f48). This checkout supplies neutral templates for new work.

Keep any local edits in the old checkout safe. Clone this repository separately and port only relevant tooling changes on a branch. For an existing installation, run `npm ci` here and follow the registration instructions below with the same installation and library paths. Check `atelier.cmd guide` and `atelier.cmd doctor` from outside the checkout. Keep the registered clone in place.

## Try without a GPU

Use Python 3.10+ and Git. These commands do not start a server.

```sh
git clone https://github.com/mcbradd/local-atelier-tools.git
cd local-atelier-tools
python atelier.py guide
python atelier.py changes --baseline workflows/image.json --input workflows/image.json
```

The last command prints an empty list for identical graphs. Change a seed in a temporary copy and compare again with `--only seed`. An unexpected field produces a nonzero exit code without printing its value.

## Scene review

Use `python atelier.py principles contract.json evidence.json` with the files from your project. The command works offline with the Python standard library. Choose limits before testing a revision. Measure the candidate against the same camera, time and light as the baseline. See the [agent guide](agents/local-atelier/SKILL.md#five-scene-principles) for the production checks and sample files.

## Installation

The full workstation targets Windows, PowerShell 7, Git, uv, FFmpeg with libx264, and an NVIDIA driver compatible with CUDA 13. The reference GPU is a 24 GB RTX 4090. Other devices need separate testing. Use a fresh directory outside your checkout. The [manifest](scripts/models.json) pins 24 files totaling 118.5 GB before reuse. Allow additional space for Python, caches and outputs. Review upstream model terms before downloading.

```powershell
$env:ATELIER_HOME = "$HOME\Atelier"
$env:ATELIER_LIBRARY = "$HOME\AI\models"
./scripts/setup.ps1 -Root $env:ATELIER_HOME -Library $env:ATELIER_LIBRARY
. "$env:ATELIER_HOME\env\Scripts\Activate.ps1"
python atelier.py doctor
```

Add `-SkipModels` to set up the Python environment alone. Repeat the two environment assignments and activation in new shells. The shared library is optional. Setup verifies model checksums and pins ComfyUI. Doctor checks file sizes, node availability, the device and FFmpeg. Keep port 8199 free for this installation. The CLI talks to the local server on loopback and starts it on demand. Never expose the server to the internet.

| Tool | Usage |
| --- | --- |
| image, edit, upscale, cutout, video | Start with text or a local JPEG, PNG or WebP. |
| mesh, pixal | Reconstruct a GLB from an isolated subject. |
| music, sfx | Generate original audio from a description. |
| material, vfx | Produce maps or a particle simulation locally. |
| changes, review, layers | Compare graphs, inspect clips or extract RGBA arrays. |
| principles | Validate five scene principles against measured limits. |
| player | Run Chrome checks with Node 24 and `npm ci`. |
| guide, doctor, free | Read usage, check the workstation or unload an idle GPU. |

[Browse examples](https://mcbradd.github.io/local-atelier-tools/#tools) or use `python atelier.py --help`. Input filenames and prompts in examples are placeholders. For generation use one GPU job at a time. With `--queue` the CLI returns a job ID. A completed blocking job prints output paths as JSON. The installation stores private graphs in `runs`, staged files in `input` and results in `output`. The listener requests an unload after five idle seconds and a queue check.

## Agent integration

Start with the [agent guide](agents/local-atelier/SKILL.md). Optional registration writes a launcher, installs the skill into existing Codex, Claude and Gemini profiles and updates their marked instructions. It replaces earlier Local Atelier registrations. Review [the script](scripts/register.ps1) first and keep the registered checkout in place.

```powershell
./scripts/register.ps1 -Root $env:ATELIER_HOME -Library $env:ATELIER_LIBRARY
& "$env:ATELIER_HOME\bin\atelier.cmd" guide
```

## Development

Use Node 24, Chrome and Python 3.10+. Run `npm ci`, `npm run check`, then `npm run dev`. Visit [the local site](http://127.0.0.1:4175/) and run `npm test` in another terminal. For media tests use the installed environment and `python scripts/test_take_review.py`. These tests generate temporary synthetic fixtures. See [the contribution guide](CONTRIBUTING.md) for task ownership, review and deployment.

The CLI and workstation scripts originated in Bradd McBrearty’s Local Atelier tooling at revision `6a82f48`. Development here is independent. The site packages Space Grotesk and IBM Plex Mono with their font licenses.
