# Avatar GPU cost (cold-small-true20)

Date: 2026-12-07 01:55 · COLD: Qwen loaded while the avatar is on screen · canvas 400×300 @ 20 fps · 10 /api/chat replies on a 20-turn conversation per row
Browser: hidden Chromium drawing on the real GPU (ANGLE OpenGL, as desktop Chrome on Linux).

| Avatar | GPU memory | Qwen CPU/GPU | Reply median | Reply slowest | vs no avatar | Avatar fps | WebGL renderer |
|---|---|---|---|---|---|---|---|
| no avatar | 7028 MiB | 21%/79% CPU/GPU | 1.14 s | 1.44 s | +0% | - | - |
| default: pixiv VRM1_Constraint_Twist_Sample | 6967 MiB | 26%/74% CPU/GPU | 1.42 s | 1.61 s | +25% | 20 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| VRoid AvatarSample_D (千駄ヶ谷渋) | 7130 MiB | 28%/72% CPU/GPU | 1.39 s | 1.90 s | +22% | 20 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| Polygonal Mind 'Rose' (100Avatars R1) | 6996 MiB | 26%/74% CPU/GPU | 1.34 s | 2.16 s | +18% | 20 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
