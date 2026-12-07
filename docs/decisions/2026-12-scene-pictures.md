# Scene pictures behind the avatar

Date: 2026-12-07. Status: approved by the developer.

## Decision

All scene pictures come from **Noraneko Games, "Anime Backgrounds"** (https://noranekogames.itch.io/yumebackground): Pack 1, Pack 2, Pack 3, the Shrine pack and the "Old" pack. They are hand-painted (no AI) by one artist, so every place has the same look.

We ship **20 places with 102 pictures**. Each picture is tagged with the time of day it shows (day, evening or night). When a conversation starts, the page picks one picture of the chosen place at random among those that match the learner's clock, so the same place looks different from one conversation to the next ("so it mixes it up", developer). The picture stays the same for the whole conversation.

## Licence and credit

From the packs' `ReadMe.txt`:
- credit "Noraneko Games" (for games: in the credits, a note with the game, or the download page);
- the assets can't be sold as they are; modifications (resizing, format change) are allowed;
- free use without contacting the artist when the project makes no money (this tutor is free and local);
- not to be used with AI (we only show them as backgrounds; no model is trained on or given them).

Credit line used in the app and README: `Background art: Noraneko Games (noranekogames.itch.io)`.

## What was searched

- Web search, 2026-12-07: `free anime visual novel backgrounds CC0 OR "CC BY" pack Japanese locations station convenience store classroom` (extended). Results: itch.io free visual-novel background listings; The Outlander "Free Japanese Backgrounds" (CC0, only 4 pictures); a Lemma Soft forum pack with a convenience store and a station (AI-assisted); Kokomaru Kobo and Art2st sample packs (AI-assisted or AI-generated); Blueberry Assets (3 free samples); OpenGameArt (CC-licensed, mixed styles).
- Web search: `Noraneko Games free visual novel backgrounds license commercial use`, then the itch.io page and the pack previews.

Rejected: AI-generated or AI-assisted packs (the developer didn't ask for AI pictures); small CC0 sets (too few places, and mixing artists breaks the one-look rule).

## Places dropped

No matching picture in this artist's packs, so (following "fewer, matching places beat many mixed ones") these spec §8 places are not offered: ramen shop, convenience store, station platform, hospital/doctor, pharmacy, hotel, airport, office, bookstore, park. A scenario set in one of them still works with the nearest place (e.g. Café, City street) or the Living room.

Pictures left out on purpose: the "lights off" dark rooms, the bathroom, the funeral scene, title screens, the see-through train overlay, a pink bedroom (the developer didn't want pink), and old-pack duplicates of newer pictures.

## Processing

Converted from PNG to WebP with Pillow: at most 1600 px on the long side (never enlarged), quality 78. 9.7 MB in total, the biggest 230 KB. Files are `web/scenes/<id>.webp` (the main picture) and `web/scenes/<id>-<time>-<n>.webp`.

## Approval

The developer approved the pack (2026-12-07, "yeah all those pictures are good"), asked to use all fitting pictures ("why not utilize all?", "so that it feels nice and mixes it up"), and approved the 20-place, 102-picture set shown at full size in the brainstorm browser ("yes lets build and implement already").

## The set

Times: day 6:00–16:59, evening 17:00–18:59, night 19:00–5:59 (learner's local clock).

| id | Label | Pictures | Source pictures (time) |
|---|---|---|---|
| `room` | Living room | 2 | Livingroom_Day (day), Livingroom_Night (night) |
| `tatami` | Japanese-style room | 3 | Sitting_Room (day), Futon_Room (day), Futon_Room_Night (night) |
| `bedroom` | Bedroom | 3 | Bedroom_Day (day), Bedroom_Evening (evening), Bedroom_Night (night) |
| `kitchen` | Kitchen | 5 | Kitchen_Day (day), Small_Apartment_Kitchen (day), Old_EncoreKitchenA (day), Kitchen_Night (night), Small_Apartment_Kitchen_Night (night) |
| `apartment` | Apartment building | 3 | Apartment_Exterior (day), Outdoor_Stairs (day), Apartment_Exterior_Night (night) |
| `laundromat` | Laundromat | 1 | Laundromat (day) |
| `restaurant` | Family restaurant | 2 | Restaurant_B (day), Restaurant_A (day) |
| `cafe` | Café | 1 | Old_Cafe (day) |
| `classroom` | Classroom | 1 | Classroom_Day (day) |
| `school` | School grounds | 2 | Old_School (day), School_Hallway_Day (day) |
| `cafeteria` | School cafeteria | 1 | Cafeteria_Day (day) |
| `city` | City street | 4 | City_Afternoon (day), City_Morning (day), City_Raining (day), City_Night (night) |
| `street` | Quiet street | 12 | Street_Spring_Day (day), Street_Summer_Day (day), Street_Autumn_Day (day), Street_Spring_Rain (day), Street_Summer_Rain (day), Street_Spring_Evening (evening), Street_Summer_Evening (evening), Street_Autumn_Evening (evening), Street_Spring_Night (night), Street_Summer_Night (night), Street_Autumn_Night (night), Street_Summer_Stars (night) |
| `shops` | Shopping backstreet | 12 | Backstreet_Spring_Day (day), Backstreet_Spring_Cloudy (day), Backstreet_Spring_Rain (day), Backstreet_Spring_Afternoon (evening), Backstreet_Spring_Night (night), Backstreet_Spring_Night_Rain (night), Backstreet_Summer_Day (day), Backstreet_Summer_Cloudy (day), Backstreet_Summer_Rain (day), Backstreet_Summer_Afternoon (evening), Backstreet_Summer_Night (night), Backstreet_Summer_Night_Rain (night) |
| `bus-stop` | Bus stop | 12 | BusStop_Spring_Day (day), BusStop_Spring_Cloudy (day), BusStop_Spring_Rain (day), BusStop_Spring_Afternoon (evening), BusStop_Spring_Night (night), BusStop_Spring_Night_Rain (night), BusStop_Summer_Day (day), BusStop_Summer_Cloudy (day), BusStop_Summer_Rain (day), BusStop_Summer_Afternoon (evening), BusStop_Summer_Night (night), BusStop_Summer_Night_Rain (night) |
| `train` | Train | 8 | Train_Day (day), Train_beach (day), Train_Day_Rain (day), Old_Train (day), Train_Evening (evening), Train_Night (night), Train_Night_Rain (night), Train_Tunnel (night) |
| `onsen` | Onsen | 2 | Onsen_Building (day), Onsen_Building_Night (night) |
| `shrine` | Shrine | 10 | Shrine_Spring_Day (day), Shrine_Summer_Day (day), Shrine_Spring_Cloudy (day), Shrine_Spring_Rain (day), Shrine_Spring_Storm (day), Shrine_Spring_Storm_Rain (day), Shrine_Spring_Evening (evening), Shrine_Summer_Evening (evening), Shrine_Spring_Night (night), Shrine_Summer_Night (night) |
| `temple` | Temple | 15 | Temple_Spring_Day (day), Temple_Summer_Day (day), Temple_Spring_Clouds (day), Temple_Summer_Clouds (day), Temple_Spring_Rain (day), Temple_Summer_Rain (day), Old_TempleDay (day), Temple_Spring_Afternoon (evening), Temple_Summer_Afternoon (evening), Old_TempleEvening (evening), Temple_Spring_Night (night), Temple_Summer_Night (night), Temple_Summer_Night_Clouds (night), Temple_Summer_Night_Rain (night), Old_TempleNight (night) |
| `festival` | Summer festival | 3 | Old_FestivalA (evening), Old_FestivalB (night), Old_FestivalC (night) |
