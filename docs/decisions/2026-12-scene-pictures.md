# Scene pictures behind the avatar

Date: 2026-12-07. Status: approved by the developer.

## Decision

All scene pictures come from **Uncle Mugen's (mugenjohncel) free visual-novel backgrounds**, shared on the Lemma Soft forums. They are 3D renders with an anime-style filter, in one consistent look. The developer downloaded two bundles of them (`pack1.zip`, `pack2.zip`, 528 pictures).

We ship **18 places with 126 pictures**, chosen to look anime-like and Japanese. Each picture is tagged with the time of day it shows (day, evening or night). When a conversation starts, the page picks one picture of the chosen place at random among those that match the learner's clock, so the same place looks different from one conversation to the next ("so it mixes it up", developer). The picture stays the same for the whole conversation.

## Licence and credit

Every folder's `Terms of Usage.txt` (quoted verbatim):

> Feel free to use for whatever purpose it may serve best.
> OK for both Commercial and Free projects.
> Modifications are OK and highly encouraged.
> Backgrounds by Uncle Mugen (mugenjohncel)
> Source- https://lemmasoft.renai.us/forums/viewtopic.php?f=52&t=17302#p226871

The "Cafe Memoria" folder has its own terms: "BG's are allowed to be used in both Free and Commercial projects. Modifications allowed only are cropping, color/hue change, photo filters (to match project overall art) and scaling. No other modifications permitted." Source: https://lemmasoft.renai.us/forums/viewtopic.php?p=331333#p331333. We only scale and re-encode.

There is no rule about AI in either text. Credit line used in the app and README: `Backgrounds by Uncle Mugen (mugenjohncel)`.

## Why not the first pack

The first approved set was Noraneko Games "Anime Backgrounds" (hand-painted). The PR review (#36) found that its rules say "NONE OF MY RELEASES ARE TO BE USED WITH AI IN ANY WAY (including but not limited to training, img2img, retouching, or paired with.)", and its FAQ refuses any "AI related purposes". An LLM tutor with the picture behind its avatar is "paired with" AI. The first version of this doc shortened that rule wrongly. The pack was dropped and none of its pictures are shipped.

## What was searched

- Web search, 2026-12-07: `free anime visual novel backgrounds CC0 OR "CC BY" pack Japanese locations station convenience store classroom` (extended). Results: itch.io free visual-novel background listings; The Outlander "Free Japanese Backgrounds" (CC0, only 4 pictures); AI-assisted or AI-generated packs (Lemma Soft forum convenience store and station pack, Kokomaru Kobo, Art2st); Blueberry Assets (3 free samples); OpenGameArt (mixed styles). Uncle Mugen's backgrounds were named there as "hundreds of anime-style backgrounds".
- Web search: `CC0 anime style background pack visual novel hand drawn no AI restriction license allows any use` (extended). Results: The Outlander (CC0, 4 pictures); Kyuririn (hand-drawn, being taken down); the itch.io "Visual Novel Backgrounds (Commercial Use + No AI)" collection.
- Pakutaso (Japanese stock photos): no AI rule, but an app that bundles the photos counts as redistribution, which is limited to small size and 100 photos.
- The developer then chose the Uncle Mugen bundles.

## What was left out

- Places with no Japanese-looking picture: ramen shop, convenience store, pharmacy, hotel, airport, bookstore, shrine, temple, onsen. A scenario set in one of them still works with the nearest place or Your room.
- Pictures that look Philippine or Western (palm-tree malls, a tapsilog shop, jeepneys, tropical houses, mansions, condos), the real-life bar photos, bathrooms, joke and test renders, flood and fire scenes, dim "early morning" versions and "lights off" versions except one (`room_night_light_off`, the only night picture of the room), and one file named after the Topaz Labs (AI upscaling) tool.

## Processing

Re-encoded as WebP with Pillow: at most 1600 px on the long side (never enlarged), quality 78. 126 files, 12,366,302 bytes in total (about 11.8 MiB), the biggest 292,534 bytes. Files are `web/scenes/<id>.webp` (the main picture) and `web/scenes/<id>-<time>-<n>.webp`.

## Approval

The developer chose these bundles after the Noraneko licence problem ("use these"), asked for only the ones that look anime and Japanese, and approved the 18-place, 126-picture set shown in the brainstorm browser ("its fine, proceed with building").

## The set

Times: day 6:00–16:59, evening 17:00–18:59, night 19:00–5:59 (learner's local clock).

| id | Label | Pictures | Source pictures (time) |
|---|---|---|---|
| `room` | Your room | 6 | Interiors/room_morning_light_on.webp (day), Interiors/room_noon_light_on.webp (day), Interiors/room_afternoon_light_on.webp (day), Interiors/room_dusk_light_on.webp (evening), Interiors/room_evening_light_on.webp (evening), Interiors/room_night_light_off.webp (night) |
| `kitchen` | Kitchen | 2 | Assorted/kitchen_day.webp (day), Assorted/kitchen_night.webp (night) |
| `cafe` | Café | 29 | Cafe Memoria/cafe_memoria_inside_01_noon.webp (day), Cafe Memoria/cafe_memoria_inside_01_morning.webp (day), Cafe Memoria/cafe_memoria_inside_01_afternoon.webp (day), Cafe Memoria/cafe_memoria_inside_01_evening.webp (evening), Cafe Memoria/cafe_memoria_inside_01_night.webp (night), Cafe Memoria/cafe_memoria_inside_02_noon.webp (day), Cafe Memoria/cafe_memoria_inside_02_morning.webp (day), Cafe Memoria/cafe_memoria_inside_02_afternoon.webp (day), Cafe Memoria/cafe_memoria_inside_02_evening.webp (evening), Cafe Memoria/cafe_memoria_inside_02_night.webp (night), Cafe Memoria/cafe_memoria_inside_03_noon.webp (day), Cafe Memoria/cafe_memoria_inside_03_morning.webp (day), Cafe Memoria/cafe_memoria_inside_03_afternoon.webp (day), Cafe Memoria/cafe_memoria_inside_03_evening.webp (evening), Cafe Memoria/cafe_memoria_inside_03_night.webp (night), Cafe Memoria/cafe_memoria_inside_04_noon.webp (day), Cafe Memoria/cafe_memoria_inside_04_morning.webp (day), Cafe Memoria/cafe_memoria_inside_04_afternoon.webp (day), Cafe Memoria/cafe_memoria_inside_04_evening.webp (evening), Cafe Memoria/cafe_memoria_inside_04_night.webp (night), Cafe Memoria/cafe_memoria_inside_05_noon.webp (day), Cafe Memoria/cafe_memoria_inside_05_morning.webp (day), Cafe Memoria/cafe_memoria_inside_05_afternoon.webp (day), Cafe Memoria/cafe_memoria_inside_05_evening.webp (evening), Cafe Memoria/cafe_memoria_inside_05_night.webp (night), Assorted/uncle_mugen_cafe_day.webp (day), Assorted/uncle_mugen_cafe_day_ver2.webp (day), Assorted/uncle_mugen_cafe_evening.webp (evening), Assorted/uncle_mugen_cafe_night.webp (night) |
| `classroom` | Classroom | 20 | School/Classroom_01_day.webp (day), School/Classroom_01_evening.webp (evening), School/Classroom_01_night.webp (night), School/Classroom_02_day.webp (day), School/Classroom_02_evening.webp (evening), School/Classroom_02_night.webp (night), School/Classroom_03_day.webp (day), School/Classroom_03_evening.webp (evening), School/Classroom_03_night.webp (night), School/Classroom_04_day.webp (day), School/Classroom_04_evening.webp (evening), School/Classroom_04_night.webp (night), School/Classroom_05_day.webp (day), School/Classroom_05_evening.webp (evening), School/Classroom_05_night.webp (night), School/classroom_morning.webp (day), School/classroom_afternoon.webp (day), School/classroom_evening.webp (evening), School/classroom_night.webp (night), School/uncle mugen school classroom 01.webp (day) |
| `hallway` | School hallway | 3 | School/school_corridor_background.webp (day), School/uncle mugen school corridor morning.webp (day), School/uncle mugen school corridor afternoon.webp (day) |
| `music-room` | Music room | 3 | School/music_room_day.webp (day), School/music_room_day_better_render.webp (day), School/music_room_not_day.webp (evening) |
| `library` | Library | 1 | School/library.webp (day) |
| `science-lab` | Science lab | 8 | School Science Lab/school_science_lab_day01.webp (day), School Science Lab/school_science_lab_day02.webp (day), School Science Lab/school_science_lab_day03.webp (day), School Science Lab/school_science_lab_day04.webp (day), School Science Lab/school_science_lab_day05.webp (day), School Science Lab/school_science_lab_day06.webp (day), School Science Lab/school_science_lab_day07.webp (day), School Science Lab/school_science_lab_day08.webp (day) |
| `rooftop` | School rooftop | 7 | School/uncle mugen rooftop noon.webp (day), School/uncle mugen rooftop morning.webp (day), School/uncle mugen rooftop afternoon.webp (day), School/uncle mugen school building rooftop day.webp (day), School/rooftop.webp (day), School/uncle mugen school building rooftop dusk.webp (evening), School/uncle mugen rooftop night.webp (night) |
| `school-gate` | School gate | 3 | School/generic_school_gate.webp (day), School/school_gate_2.webp (day), School/applegate school gate 3 entrance.webp (day) |
| `street` | Quiet street | 17 | Modern Urban/street_redux_day.webp (day), Modern Urban/street_day.webp (day), Modern Urban/street_ordinary.webp (day), Modern Urban/street_background_02.webp (day), Modern Urban/street_background_house_front.webp (day), Modern Urban/Street Background.webp (day), Modern Urban/urban_day.webp (day), Modern Urban/home_morning.webp (day), Modern Urban/street_bg_noon.webp (day), Modern Urban/street_bg_rain.webp (day), Modern Urban/street_redux_evening.webp (evening), Modern Urban/urban_dusk.webp (evening), Modern Urban/home_evening.webp (evening), Modern Urban/street_bg_evening.webp (evening), Modern Urban/street_redux_night.webp (night), Modern Urban/urban_night.webp (night), Modern Urban/home_night.webp (night) |
| `station` | Train station | 4 | Assorted/train_station_morning copy.webp (day), Assorted/train_station_noon copy.webp (day), Assorted/train_station_almost_dusk copy.webp (evening), Assorted/train_station_night copy.webp (night) |
| `train` | Train | 1 | Assorted/train_one.webp (day) |
| `bus-stop` | Bus stop | 4 | Park Urban/bus stop noon.webp (day), Park Urban/bus stop morning.webp (day), Park Urban/bus stop evening.webp (evening), Park Urban/bus stop night.webp (night) |
| `park` | Park | 9 | Modern Urban/lets_pretend_they_are_cherry_blossom.webp (day), Modern Urban/park_day.webp (day), Modern Urban/park_afternoon.webp (day), Modern Urban/generic_bg_park.webp (day), Modern Urban/childrens_park_day.webp (day), Modern Urban/park_evening.webp (evening), Modern Urban/childrens_park_evening.webp (evening), Modern Urban/park_night.webp (night), Modern Urban/childrens_park_night.webp (night) |
| `hospital` | Hospital | 2 | Assorted/bg_hospital_room.webp (day), Assorted/hospital.webp (day) |
| `office` | Office | 1 | Assorted/future_office.webp (day) |
| `beach` | Beach | 6 | Nature too/sort_of_beautiful_beach_day.webp (day), Nature/beach_noon.webp (day), Nature too/sort_of_beautiful_beach_sunset.webp (evening), Nature/beach_sunset.webp (evening), Nature too/sort_of_beautiful_beach_night.webp (night), Nature/beach_night_with_moon.webp (night) |
