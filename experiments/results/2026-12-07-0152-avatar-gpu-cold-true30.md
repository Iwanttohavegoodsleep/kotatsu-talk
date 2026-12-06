# Avatar GPU cost (cold-true30)

Date: 2026-12-07 01:52 · COLD: Qwen loaded while the avatar is on screen · canvas 600×400 @ 30 fps · 10 /api/chat replies on a 20-turn conversation per row
Browser: hidden Chromium drawing on the real GPU (ANGLE OpenGL, as desktop Chrome on Linux).

| Avatar | GPU memory | Qwen CPU/GPU | Reply median | Reply slowest | vs no avatar | Avatar fps | WebGL renderer |
|---|---|---|---|---|---|---|---|
| no avatar | 6989 MiB | 21%/79% CPU/GPU | 1.15 s | 1.64 s | +0% | - | - |
| default: pixiv VRM1_Constraint_Twist_Sample | 7073 MiB | 26%/74% CPU/GPU | 1.43 s | 2.48 s | +24% | 30 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| VRoid AvatarSample_D (千駄ヶ谷渋) | 6950 MiB | 30%/70% CPU/GPU | 1.49 s | 2.04 s | +30% | 31 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
| Polygonal Mind 'Rose' (100Avatars R1) | 6937 MiB | 26%/74% CPU/GPU | 1.35 s | 1.45 s | +17% | 30 | ANGLE (NVIDIA Corporation, NVIDIA GeForce RTX 3050/PCIe/SSE2, OpenGL ES 3.2) |
