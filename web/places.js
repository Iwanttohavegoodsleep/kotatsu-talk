// Scene pictures for the avatar window: the places the learner picks in
// setup, each with its bundled pictures tagged by the time of day they show.
// Pure data + small pure functions, no DOM, so node --test can cover it.

export const DEFAULT_PLACE_ID = "room";
export const PLACE_KEY = "tutor-place";

const CREDIT = "Backgrounds by Uncle Mugen (mugenjohncel)";

export const PLACES = [
  {
    id: "room",
    label: "Your room",
    image: "/scenes/room.webp",
    images: [
      { src: "/scenes/room.webp", time: "day" },
      { src: "/scenes/room-day-1.webp", time: "day" },
      { src: "/scenes/room-day-2.webp", time: "day" },
      { src: "/scenes/room-evening-1.webp", time: "evening" },
      { src: "/scenes/room-evening-2.webp", time: "evening" },
      { src: "/scenes/room-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "kitchen",
    label: "Kitchen",
    image: "/scenes/kitchen.webp",
    images: [
      { src: "/scenes/kitchen.webp", time: "day" },
      { src: "/scenes/kitchen-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "cafe",
    label: "Café",
    image: "/scenes/cafe.webp",
    images: [
      { src: "/scenes/cafe.webp", time: "day" },
      { src: "/scenes/cafe-day-1.webp", time: "day" },
      { src: "/scenes/cafe-day-2.webp", time: "day" },
      { src: "/scenes/cafe-evening-1.webp", time: "evening" },
      { src: "/scenes/cafe-night-1.webp", time: "night" },
      { src: "/scenes/cafe-day-3.webp", time: "day" },
      { src: "/scenes/cafe-day-4.webp", time: "day" },
      { src: "/scenes/cafe-day-5.webp", time: "day" },
      { src: "/scenes/cafe-evening-2.webp", time: "evening" },
      { src: "/scenes/cafe-night-2.webp", time: "night" },
      { src: "/scenes/cafe-day-6.webp", time: "day" },
      { src: "/scenes/cafe-day-7.webp", time: "day" },
      { src: "/scenes/cafe-day-8.webp", time: "day" },
      { src: "/scenes/cafe-evening-3.webp", time: "evening" },
      { src: "/scenes/cafe-night-3.webp", time: "night" },
      { src: "/scenes/cafe-day-9.webp", time: "day" },
      { src: "/scenes/cafe-day-10.webp", time: "day" },
      { src: "/scenes/cafe-day-11.webp", time: "day" },
      { src: "/scenes/cafe-evening-4.webp", time: "evening" },
      { src: "/scenes/cafe-night-4.webp", time: "night" },
      { src: "/scenes/cafe-day-12.webp", time: "day" },
      { src: "/scenes/cafe-day-13.webp", time: "day" },
      { src: "/scenes/cafe-day-14.webp", time: "day" },
      { src: "/scenes/cafe-evening-5.webp", time: "evening" },
      { src: "/scenes/cafe-night-5.webp", time: "night" },
      { src: "/scenes/cafe-day-15.webp", time: "day" },
      { src: "/scenes/cafe-day-16.webp", time: "day" },
      { src: "/scenes/cafe-evening-6.webp", time: "evening" },
      { src: "/scenes/cafe-night-6.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "classroom",
    label: "Classroom",
    image: "/scenes/classroom.webp",
    images: [
      { src: "/scenes/classroom.webp", time: "day" },
      { src: "/scenes/classroom-evening-1.webp", time: "evening" },
      { src: "/scenes/classroom-night-1.webp", time: "night" },
      { src: "/scenes/classroom-day-1.webp", time: "day" },
      { src: "/scenes/classroom-evening-2.webp", time: "evening" },
      { src: "/scenes/classroom-night-2.webp", time: "night" },
      { src: "/scenes/classroom-day-2.webp", time: "day" },
      { src: "/scenes/classroom-evening-3.webp", time: "evening" },
      { src: "/scenes/classroom-night-3.webp", time: "night" },
      { src: "/scenes/classroom-day-3.webp", time: "day" },
      { src: "/scenes/classroom-evening-4.webp", time: "evening" },
      { src: "/scenes/classroom-night-4.webp", time: "night" },
      { src: "/scenes/classroom-day-4.webp", time: "day" },
      { src: "/scenes/classroom-evening-5.webp", time: "evening" },
      { src: "/scenes/classroom-night-5.webp", time: "night" },
      { src: "/scenes/classroom-day-5.webp", time: "day" },
      { src: "/scenes/classroom-day-6.webp", time: "day" },
      { src: "/scenes/classroom-evening-6.webp", time: "evening" },
      { src: "/scenes/classroom-night-6.webp", time: "night" },
      { src: "/scenes/classroom-day-7.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "hallway",
    label: "School hallway",
    image: "/scenes/hallway.webp",
    images: [
      { src: "/scenes/hallway.webp", time: "day" },
      { src: "/scenes/hallway-day-1.webp", time: "day" },
      { src: "/scenes/hallway-day-2.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "music-room",
    label: "Music room",
    image: "/scenes/music-room.webp",
    images: [
      { src: "/scenes/music-room.webp", time: "day" },
      { src: "/scenes/music-room-day-1.webp", time: "day" },
      { src: "/scenes/music-room-evening-1.webp", time: "evening" },
    ],
    credit: CREDIT,
  },
  {
    id: "library",
    label: "Library",
    image: "/scenes/library.webp",
    images: [
      { src: "/scenes/library.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "science-lab",
    label: "Science lab",
    image: "/scenes/science-lab.webp",
    images: [
      { src: "/scenes/science-lab.webp", time: "day" },
      { src: "/scenes/science-lab-day-1.webp", time: "day" },
      { src: "/scenes/science-lab-day-2.webp", time: "day" },
      { src: "/scenes/science-lab-day-3.webp", time: "day" },
      { src: "/scenes/science-lab-day-4.webp", time: "day" },
      { src: "/scenes/science-lab-day-5.webp", time: "day" },
      { src: "/scenes/science-lab-day-6.webp", time: "day" },
      { src: "/scenes/science-lab-day-7.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "rooftop",
    label: "School rooftop",
    image: "/scenes/rooftop.webp",
    images: [
      { src: "/scenes/rooftop.webp", time: "day" },
      { src: "/scenes/rooftop-day-1.webp", time: "day" },
      { src: "/scenes/rooftop-day-2.webp", time: "day" },
      { src: "/scenes/rooftop-day-3.webp", time: "day" },
      { src: "/scenes/rooftop-day-4.webp", time: "day" },
      { src: "/scenes/rooftop-evening-1.webp", time: "evening" },
      { src: "/scenes/rooftop-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "school-gate",
    label: "School gate",
    image: "/scenes/school-gate.webp",
    images: [
      { src: "/scenes/school-gate.webp", time: "day" },
      { src: "/scenes/school-gate-day-1.webp", time: "day" },
      { src: "/scenes/school-gate-day-2.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "street",
    label: "Quiet street",
    image: "/scenes/street.webp",
    images: [
      { src: "/scenes/street.webp", time: "day" },
      { src: "/scenes/street-day-1.webp", time: "day" },
      { src: "/scenes/street-day-2.webp", time: "day" },
      { src: "/scenes/street-day-3.webp", time: "day" },
      { src: "/scenes/street-day-4.webp", time: "day" },
      { src: "/scenes/street-day-5.webp", time: "day" },
      { src: "/scenes/street-day-6.webp", time: "day" },
      { src: "/scenes/street-day-7.webp", time: "day" },
      { src: "/scenes/street-day-8.webp", time: "day" },
      { src: "/scenes/street-day-9.webp", time: "day" },
      { src: "/scenes/street-evening-1.webp", time: "evening" },
      { src: "/scenes/street-evening-2.webp", time: "evening" },
      { src: "/scenes/street-evening-3.webp", time: "evening" },
      { src: "/scenes/street-evening-4.webp", time: "evening" },
      { src: "/scenes/street-night-1.webp", time: "night" },
      { src: "/scenes/street-night-2.webp", time: "night" },
      { src: "/scenes/street-night-3.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "station",
    label: "Train station",
    image: "/scenes/station.webp",
    images: [
      { src: "/scenes/station.webp", time: "day" },
      { src: "/scenes/station-day-1.webp", time: "day" },
      { src: "/scenes/station-evening-1.webp", time: "evening" },
      { src: "/scenes/station-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "train",
    label: "Train",
    image: "/scenes/train.webp",
    images: [
      { src: "/scenes/train.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "bus-stop",
    label: "Bus stop",
    image: "/scenes/bus-stop.webp",
    images: [
      { src: "/scenes/bus-stop.webp", time: "day" },
      { src: "/scenes/bus-stop-day-1.webp", time: "day" },
      { src: "/scenes/bus-stop-evening-1.webp", time: "evening" },
      { src: "/scenes/bus-stop-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "park",
    label: "Park",
    image: "/scenes/park.webp",
    images: [
      { src: "/scenes/park.webp", time: "day" },
      { src: "/scenes/park-day-1.webp", time: "day" },
      { src: "/scenes/park-day-2.webp", time: "day" },
      { src: "/scenes/park-day-3.webp", time: "day" },
      { src: "/scenes/park-day-4.webp", time: "day" },
      { src: "/scenes/park-evening-1.webp", time: "evening" },
      { src: "/scenes/park-evening-2.webp", time: "evening" },
      { src: "/scenes/park-night-1.webp", time: "night" },
      { src: "/scenes/park-night-2.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "hospital",
    label: "Hospital",
    image: "/scenes/hospital.webp",
    images: [
      { src: "/scenes/hospital.webp", time: "day" },
      { src: "/scenes/hospital-day-1.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "office",
    label: "Office",
    image: "/scenes/office.webp",
    images: [
      { src: "/scenes/office.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "beach",
    label: "Beach",
    image: "/scenes/beach.webp",
    images: [
      { src: "/scenes/beach.webp", time: "day" },
      { src: "/scenes/beach-day-1.webp", time: "day" },
      { src: "/scenes/beach-evening-1.webp", time: "evening" },
      { src: "/scenes/beach-evening-2.webp", time: "evening" },
      { src: "/scenes/beach-night-1.webp", time: "night" },
      { src: "/scenes/beach-night-2.webp", time: "night" },
    ],
    credit: CREDIT,
  },
];

// 6-16 is day, 17-18 evening, anything else night. An hour that is not an
// integer 0-23 counts as day.
export function timeOfDay(hour) {
  if (!Number.isInteger(hour) || hour < 0 || hour > 23) return "day";
  if (hour >= 6 && hour <= 16) return "day";
  if (hour >= 17 && hour <= 18) return "evening";
  return "night";
}

// The place with this id, or the default place for anything unknown.
export function placeById(id) {
  return PLACES.find((p) => p.id === id) ?? PLACES.find((p) => p.id === DEFAULT_PLACE_ID);
}

// One random picture of the place that fits the time of day; if the place has
// none for it, any of its pictures. Called once per conversation.
export function pickImage(place, hour, random = Math.random) {
  const p = PLACES.includes(place) ? place : placeById(DEFAULT_PLACE_ID);
  const matching = p.images.filter((i) => i.time === timeOfDay(hour));
  const pool = matching.length > 0 ? matching : p.images;
  const index = Math.min(Math.floor(random() * pool.length), pool.length - 1);
  return pool[index].src;
}
