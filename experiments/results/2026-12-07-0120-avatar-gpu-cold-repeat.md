# Avatar GPU cost (cold-repeat)

Date: 2026-12-07 01:20 · COLD: Qwen loaded while the avatar is on screen · canvas 600×400 @ 30 fps · 10 /api/chat replies on a 20-turn conversation per row
Browser: hidden Chromium drawing on the real GPU (ANGLE OpenGL, as desktop Chrome on Linux).

| Avatar | GPU memory | Qwen CPU/GPU | Reply median | Reply slowest | vs no avatar | Avatar fps | WebGL renderer |
|---|---|---|---|---|---|---|---|
| no avatar | 7050 MiB | 15%/85% CPU/GPU | 0.96 s | 1.37 s | +0% | - | - |
| default (pixiv VRM 1.0 sample) | 6960 MiB | 19%/81% CPU/GPU | 1.01 s | 1.20 s | +6% | 22 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| (a) VRoid AvatarSample_D, VRM 0.x | 7027 MiB | 21%/79% CPU/GPU | 1.13 s | 1.42 s | +18% | 22 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| (c) Polygonal Mind Rose, low-poly | 7041 MiB | 17%/83% CPU/GPU | 1.10 s | 1.44 s | +15% | 22 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
