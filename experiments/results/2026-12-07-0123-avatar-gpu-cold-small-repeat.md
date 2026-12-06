# Avatar GPU cost (cold-small-repeat)

Date: 2026-12-07 01:23 · COLD: Qwen loaded while the avatar is on screen · canvas 400×300 @ 20 fps · 10 /api/chat replies on a 20-turn conversation per row
Browser: hidden Chromium drawing on the real GPU (ANGLE OpenGL, as desktop Chrome on Linux).

| Avatar | GPU memory | Qwen CPU/GPU | Reply median | Reply slowest | vs no avatar | Avatar fps | WebGL renderer |
|---|---|---|---|---|---|---|---|
| no avatar | 7040 MiB | 15%/85% CPU/GPU | 0.94 s | 1.25 s | +0% | - | - |
| default (pixiv VRM 1.0 sample) | 6941 MiB | 19%/81% CPU/GPU | 1.05 s | 1.40 s | +12% | 19 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| (a) VRoid AvatarSample_D, VRM 0.x | 6975 MiB | 21%/79% CPU/GPU | 1.17 s | 1.40 s | +25% | 19 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| (c) Polygonal Mind Rose, low-poly | 6960 MiB | 17%/83% CPU/GPU | 0.93 s | 1.48 s | -1% | 19 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
