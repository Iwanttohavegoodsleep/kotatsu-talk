# Avatar GPU cost (cold)

Date: 2026-12-07 01:18 · COLD: Qwen loaded while the avatar is on screen · canvas 600×400 @ 30 fps · 10 /api/chat replies on a 20-turn conversation per row
Browser: hidden Chromium drawing on the real GPU (ANGLE OpenGL, as desktop Chrome on Linux).

| Avatar | GPU memory | Qwen CPU/GPU | Reply median | Reply slowest | vs no avatar | Avatar fps | WebGL renderer |
|---|---|---|---|---|---|---|---|
| no avatar | 6954 MiB | 17%/83% CPU/GPU | 0.97 s | 1.09 s | +0% | - | - |
| default (pixiv VRM 1.0 sample) | 7033 MiB | 19%/81% CPU/GPU | 1.06 s | 1.53 s | +9% | 22 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| (a) VRoid AvatarSample_D, VRM 0.x | 7017 MiB | 21%/79% CPU/GPU | 1.20 s | 2.29 s | +24% | 22 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| (c) Polygonal Mind Rose, low-poly | 7016 MiB | 17%/83% CPU/GPU | 0.94 s | 1.21 s | -3% | 22 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
