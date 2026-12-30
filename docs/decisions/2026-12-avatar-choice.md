# Decision: avatar libraries, default avatar and test avatars

Date: 2026-12-07
Status: **Decided (Plan 4 Task 1).** Default avatar changed 2026-12-23, 2026-12-29 and 2026-12-30, see the last three sections; the lines about the old default below are history. Libraries: three.js **0.187.0** + @pixiv/three-vrm **3.6.1**, vendored. Default avatar: **pixiv VRM1_Constraint_Twist_Sample** (VRM 1.0). Credit text (`DEFAULT_AVATAR_CREDIT`): `Avatar: VRM1_Constraint_Twist_Sample by pixiv Inc. (VRM Public License 1.0, redistribution allowed)`

The design's rule (developer, 2026-12-07): any `.vrm` the learner brings must work, so effort goes into 3 different test avatars; the default is simply one of them that may be redistributed.

## What was searched (2026-12-07)

- npm registry (`npm view`): `@pixiv/three-vrm` latest **3.6.1** (modified 2026-12-01), `peerDependencies: { three: '>=0.137' }`; `three` latest **0.187.0**.
  https://www.npmjs.com/package/@pixiv/three-vrm , https://github.com/pixiv/three-vrm/
- VRM license fields and the VRM Public License: https://vrm.dev/en/vrm/meta/license/ , https://vrm.dev/en/licenses/1.0
- VRoid Studio CC0 sample models: https://opengameart.org/content/vroid-studio-cc0-models
- Open avatar registry with per-collection licenses and direct links: https://github.com/toxsam/open-source-avatars (`data/projects.json`, `data/avatars/*.json`)
- three-vrm's own sample models: `packages/three-vrm/examples/models/` in pixiv/three-vrm.

Every license below was read from the **embedded VRM meta inside the file** (a small GLB reader), not only from the listing, because listings and files can disagree.

## Libraries

| Library | Version | Vendored files (`web/vendor/`) | License |
|---|---|---|---|
| three.js | 0.187.0 | `three/build/three.module.js`, `three/build/three.core.js`, `three/examples/jsm/loaders/GLTFLoader.js`, `three/examples/jsm/utils/{BufferGeometryUtils,SkeletonUtils}.js` | MIT (`three/LICENSE`) |
| @pixiv/three-vrm | 3.6.1 | `three-vrm/three-vrm.module.min.js` | MIT (`three-vrm/LICENSE`) |
| @pixiv/three-vrm-animation | 3.6.1 (Plan 6 Task 1, 2026-12-08) | `three-vrm-animation/three-vrm-animation.module.min.js` | MIT (`three-vrm-animation/LICENSE`) |

Import map: `three` → `/vendor/three/build/three.module.js`, `three/addons/` → `/vendor/three/examples/jsm/`, `@pixiv/three-vrm` → `/vendor/three-vrm/three-vrm.module.min.js`, `@pixiv/three-vrm-animation` → `/vendor/three-vrm-animation/three-vrm-animation.module.min.js`. Taken from the npm tarballs (`npm pack`), unmodified. About 2.5 MB. three-vrm-animation 3.6.1 matches three-vrm 3.6.1 (`npm view`: `peerDependencies: { three: '>=0.137' }`, so three 0.187.0 is fine); it plays the `.vrma` clips in `web/motions/` (BOOTH 9262554, CC0, see `web/motions/README.md`).

## Test avatars (`experiments/avatars.json`)

| | Avatar | VRM | Size | Embedded license | Why it's in the set |
|---|---|---|---|---|---|
| (b) **default** | pixiv VRM1_Constraint_Twist_Sample (anime girl) | 1.0 | 10.8 MB | `allowRedistribution: true`, `creditNotation: unnecessary`, modification + redistribution allowed, (c) 2022 pixiv Inc., VRM Public License 1.0 | Newer format; every standard expression. Small enough to commit (≤ 15 MB), so it is `web/avatars/default.vrm`. |
| (a) | VRoid AvatarSample_D 千駄ヶ谷渋 | 0.x | 16.9 MB | VRoid Hub license: everyone, redistribution=allow, credit=unnecessary, modification=allow | VRoid Studio girl in the older format: 0.x preset names (joy/sorrow/fun) that three-vrm must map, and **no `surprised`**. Heaviest of the three. |
| (c) | Polygonal Mind "Rose" (100Avatars R1) | 0.x | 2.4 MB | `licenseName: CC0` | Another tool and style: low-poly, different proportions, mouth + blink only, **no emotions at all**. |

(a) and (c) are not committed. Fetch them once with `uv run python experiments/fetch_test_avatars.py`: it downloads each URL in `avatars.json` into `~/.cache/japanese-tutor/test-avatars/` and unzips (a). Checked from an empty cache on 2026-12-07: both files came out byte-identical to the ones measured here.

**Rejected:** Polygonal Mind / VIPE "Xmas Chibis": the registry lists the collection as CC0, but the file's embedded meta says `licenseName: Redistribution_Prohibited`, `allowedUserName: ExplicitlyLicensedPerson`.

**Gap:** the plan asked for one test avatar of ≥ 20 MB (a typical heavy VTuber model). The heaviest freely licensed one found is (a) at 16.9 MB. A heavier model the learner brings may cost more GPU memory than measured here; re-run the measurement on any file with `uv run python experiments/avatar_timing.py --cold --avatar PATH.vrm`.

## GPU cost (measured 2026-12-07, `experiments/avatar_timing.py`)

The browser was a hidden Chromium drawing on the real RTX 3050 (`--ignore-gpu-blocklist --enable-gpu --use-angle=gl-egl`, giving `ANGLE (NVIDIA … RTX 3050 …, OpenGL ES 3.2)`; Chrome isn't installed, and Chromium uses the same path). Each row is 10 `/api/chat` replies on a 20-turn conversation.

Re-run: `uv run python experiments/avatar_timing.py --cold` (needs the app on :8000, Ollama, and the fetched test avatars).

**Correction (PR #28 review):** the first runs below were labelled "@ 30 fps" and "@ 20 fps", but the spike's frame limiter dropped frames, so they really drew at ~22 and ~19 fps. The limiter is fixed (it now draws at exactly 30 and 20 fps) and the cold runs were repeated; those repeats are the numbers to use.

**Cold runs at the real frame rate** (`-0152-avatar-gpu-cold-true30.md`, `-0155-avatar-gpu-cold-small-true20.md`):

| Avatar | Qwen on CPU (no avatar: 21%) | Reply vs no avatar, 600×400 @ 30 | at 400×300 @ 20 |
|---|---|---|---|
| default (10.8 MB) | 26% | +24% (1.43 s) | +25% (1.42 s) |
| (a) VRoid (16.9 MB) | 30% | +30% (1.49 s) | +22% (1.39 s) |
| (c) Rose (2.4 MB) | 26% | +17% (1.35 s) | +18% (1.34 s) |

With no avatar a reply took 1.15 s in these runs, so an avatar adds about 0.2–0.35 s. **Every** avatar now misses the +15% rule, the light low-poly one too, and a smaller, slower canvas doesn't help. So most of the cost is the browser holding a GPU drawing context while Qwen loads (Qwen gets pushed a bit more onto the CPU), not the model's size or textures. The 1024 px texture cap may therefore save little; Task 4's real gate (below) is what decides.

**Earlier runs, mislabelled frame rate** (kept for the record):

**Warm run** (Qwen loaded *before* the avatar; `-0116-avatar-gpu.md`): Qwen's split stayed 15%/85% CPU/GPU, so drawing alone costs little; the reply medians were 0.88 s with no avatar, then +0%, +9% and +22% (noise: the 22% was the lightest model).

**Cold runs** (Qwen loaded *while* the avatar is on screen, as after Ollama's idle unload in real use; `-cold`, `-cold-repeat`, `-cold-small`, `-cold-small-repeat`):

| Avatar | Qwen on CPU (no avatar: 15–17%) | Reply vs no avatar, 600×400 @ 30 | at 400×300 @ 20 |
|---|---|---|---|
| default (10.8 MB) | 19% | +9%, +6% | +18%, +12% |
| (a) VRoid (16.9 MB) | 21% | +24%, +18% | +25%, +25% |
| (c) Rose (2.4 MB) | 17% | −3%, +15% | +15%, −1% |

("@ 30" really drew ~22 fps, "@ 20" ~19 fps.) With no avatar a reply took about 0.9–1.0 s, so the heavy model added ~0.2 s.

**Call:** this doesn't fit the plan's +15% rule (in the first runs for the heavy model; in the corrected runs for every avatar). The developer chose **option 1** (2026-12-07):
- avatar **on** by default;
- an Avatar on/off switch for slower machines;
- textures capped at 1024 px on load;
- the spec's real limits (browser-check median ≤ 2000 ms, slowest < 3000 ms, release to speech) gated in Task 4 with the avatar on the real GPU. If those fail, it comes back to the developer.

Rejected: option 2 (switch default off), because it works against the avatar's purpose (eye candy).

## New default avatar (2026-12-23)

The developer picked a VRoid Studio 1.2.0 model as the default "for now": VRM 0.x, 19.8 MB, all moods including surprised. Its embedded meta allows everyone to use, modify and redistribute it, commercially too, and needs no credit (sexual expression is disallowed); the author and title fields are empty. Credit text: `Avatar: made with VRoid Studio (redistribution allowed)`.

The pixiv model stays in the test set (fetched into the cache like the others), because it is the only VRM 1.0 file. The set is now 4 avatars.

## New default avatar (2026-12-29)

The developer picked "schoolgirly" by mug: VRM 0.x, 17.1 MB, all moods including surprised. It replaces the 2026-12-23 model, whose clothes showed grey patches. Source: the license fields inside the file (`otherPermissionUrl`, VRoid Hub license version 1).

- Allowed: use by everyone, commercial use, redistribution.
- **Credit is required.** Credit text: `Avatar: schoolgirly by mug (VRoid Hub license)`. Don't remove it from the page.
- **Changing the file is not allowed.** `web/avatars/default.vrm` is the original file, byte for byte. Never repair, shrink or re-export it.

## New default avatar (2026-12-30)

The developer picked "Student" by HH: VRM 0.x, 16.8 MB, all moods including surprised. It replaces "schoolgirly" by mug, so the credit and no-changes rules above no longer apply to the shipped file. Source: the license fields inside the file (`otherPermissionUrl`, VRoid Hub license version 1).

- Allowed: use by everyone, commercial use, redistribution, changing the file.
- Credit is not required. The page still shows it: `Avatar: Student by HH (VRoid Hub license)`.
- `web/avatars/default.vrm` is the original file, byte for byte.
