# Avatar GPU cost (cold-small)

Date: 2026-12-07 01:21 · COLD: Qwen loaded while the avatar is on screen · canvas 400×300 @ 20 fps · 10 /api/chat replies on a 20-turn conversation per row
Browser: hidden Chromium drawing on the real GPU (ANGLE OpenGL, as desktop Chrome on Linux).

| Avatar | GPU memory | Qwen CPU/GPU | Reply median | Reply slowest | vs no avatar | Avatar fps | WebGL renderer |
|---|---|---|---|---|---|---|---|
| no avatar | 7033 MiB | 15%/85% CPU/GPU | 0.87 s | 1.90 s | +0% | - | - |
| default (pixiv VRM 1.0 sample) | 7065 MiB | 17%/83% CPU/GPU | 1.02 s | 1.64 s | +18% | 19 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| (a) VRoid AvatarSample_D, VRM 0.x | 6954 MiB | 21%/79% CPU/GPU | 1.08 s | 2.55 s | +25% | 19 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| (c) Polygonal Mind Rose, low-poly | 6932 MiB | 17%/83% CPU/GPU | 0.99 s | 1.22 s | +15% | 19 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
