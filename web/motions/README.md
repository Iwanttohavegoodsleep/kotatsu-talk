# Motion clips (`.vrma`)

Source: BOOTH item [9262554](https://booth.pm/ja/items/9262554), 長生万屋,
"【無料：CC0】VRMA（VRM用モーションファイル77個詰合せ)" (77 VRM motion files, free).

License: **CC0** — the author's own line: 「CC0で個人・法人問わず商用フリーです、好きなように自己責任でご活用願います。」
(CC0, free for personal and commercial use by anyone; please use it at your own risk, as you like.)

**Role: the fallback.** Since the Mixamo follow-up (spec
`docs/specs/2026-12-24-mixamo-body-face-design.md`), these CC0 clips are the
per-role fallback: when the developer's Mixamo FBX clips (served at
`/mixamo/<name>.fbx` from `TUTOR_MIXAMO_DIR`, never committed) are missing for a
role, the CC0 clip for that role plays instead. `surprised` and `heart` have no
Mixamo clip and always use these. Without the Mixamo folder, everything works
exactly as before with these clips alone.

The 17 clips below are copied from the pack with short ASCII names and played on
the avatar via `@pixiv/three-vrm-animation` (see `docs/specs/2026-12-08-avatar-gestures-design.md` §4.1).

| Name in `web/motions/` | Original file in the pack |
|---|---|
| `idle-shy.vrma` | `待機/Standing shyly, hands clasped behind the back, gently swayin.vrma` |
| `idle-clasped.vrma` | `待機/clasped arm in standing and slightly outspoken, face side to.vrma` |
| `idle-foot.vrma` | `立ち/Standing with one foot turned inward, holding the ends of th.vrma` |
| `explain-1.vrma` | `待機/Standing, gesture with both hands as if explaining something.vrma` |
| `explain-2.vrma` | `待機/Standing, gesture with both hands as if explaining something1.vrma` |
| `explain-3.vrma` | `待機/Standing, gesture with both hands as if explaining something3.vrma` |
| `explain-4.vrma` | `待機/Standing, gesture with both hands as if explaining something4.vrma` |
| `wave.vrma` | `立ち/Standing, greet happily with a large wave..vrma` |
| `wave-small.vrma` | `立ち/Standing close, gently waving with both hands and smiling wa.vrma` |
| `bow.vrma` | `立ち/Standing, bow politely, then raise the head with a warm smil.vrma` |
| `clap.vrma` | `立ち/Standing, clap happily and make a small jump in place..vrma` |
| `fist-pump.vrma` | `立ち/Standing, make a small double fist pump with a joyful expres.vrma` |
| `cheeks.vrma` | `立ち/Standing with both hands near the cheeks, smiling brightly w.vrma` |
| `surprise.vrma` | `立ち/Standing, cover the mouth with both hands in surprise and ta.vrma` |
| `shy.vrma` | `立ち/Standing, smile shyly and scratch the back of the head with .vrma` |
| `cheek-tilt.vrma` | `立ち/Standing with one hand on the cheek, tilting the head and sm.vrma` |
| `heart.vrma` | `立ち/Standing with one hand making a small heart gesture near the.vrma` |
