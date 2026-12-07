// Scene pictures for the avatar window: the places the learner picks in
// setup, each with its bundled pictures tagged by the time of day they show.
// Pure data + small pure functions, no DOM, so node --test can cover it.

export const DEFAULT_PLACE_ID = "room";
export const PLACE_KEY = "tutor-place";

const CREDIT = "Background art: Noraneko Games (noranekogames.itch.io)";

export const PLACES = [
  {
    id: "room",
    label: "Living room",
    image: "/scenes/room.webp",
    images: [
      { src: "/scenes/room.webp", time: "day" },
      { src: "/scenes/room-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "tatami",
    label: "Japanese-style room",
    image: "/scenes/tatami.webp",
    images: [
      { src: "/scenes/tatami.webp", time: "day" },
      { src: "/scenes/tatami-day-1.webp", time: "day" },
      { src: "/scenes/tatami-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "bedroom",
    label: "Bedroom",
    image: "/scenes/bedroom.webp",
    images: [
      { src: "/scenes/bedroom.webp", time: "day" },
      { src: "/scenes/bedroom-evening-1.webp", time: "evening" },
      { src: "/scenes/bedroom-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "kitchen",
    label: "Kitchen",
    image: "/scenes/kitchen.webp",
    images: [
      { src: "/scenes/kitchen.webp", time: "day" },
      { src: "/scenes/kitchen-day-1.webp", time: "day" },
      { src: "/scenes/kitchen-day-2.webp", time: "day" },
      { src: "/scenes/kitchen-night-1.webp", time: "night" },
      { src: "/scenes/kitchen-night-2.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "apartment",
    label: "Apartment building",
    image: "/scenes/apartment.webp",
    images: [
      { src: "/scenes/apartment.webp", time: "day" },
      { src: "/scenes/apartment-day-1.webp", time: "day" },
      { src: "/scenes/apartment-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "laundromat",
    label: "Laundromat",
    image: "/scenes/laundromat.webp",
    images: [
      { src: "/scenes/laundromat.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "restaurant",
    label: "Family restaurant",
    image: "/scenes/restaurant.webp",
    images: [
      { src: "/scenes/restaurant.webp", time: "day" },
      { src: "/scenes/restaurant-day-1.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "cafe",
    label: "Café",
    image: "/scenes/cafe.webp",
    images: [
      { src: "/scenes/cafe.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "classroom",
    label: "Classroom",
    image: "/scenes/classroom.webp",
    images: [
      { src: "/scenes/classroom.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "school",
    label: "School grounds",
    image: "/scenes/school.webp",
    images: [
      { src: "/scenes/school.webp", time: "day" },
      { src: "/scenes/school-day-1.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "cafeteria",
    label: "School cafeteria",
    image: "/scenes/cafeteria.webp",
    images: [
      { src: "/scenes/cafeteria.webp", time: "day" },
    ],
    credit: CREDIT,
  },
  {
    id: "city",
    label: "City street",
    image: "/scenes/city.webp",
    images: [
      { src: "/scenes/city.webp", time: "day" },
      { src: "/scenes/city-day-1.webp", time: "day" },
      { src: "/scenes/city-day-2.webp", time: "day" },
      { src: "/scenes/city-night-1.webp", time: "night" },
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
      { src: "/scenes/street-evening-1.webp", time: "evening" },
      { src: "/scenes/street-evening-2.webp", time: "evening" },
      { src: "/scenes/street-evening-3.webp", time: "evening" },
      { src: "/scenes/street-night-1.webp", time: "night" },
      { src: "/scenes/street-night-2.webp", time: "night" },
      { src: "/scenes/street-night-3.webp", time: "night" },
      { src: "/scenes/street-night-4.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "shops",
    label: "Shopping backstreet",
    image: "/scenes/shops.webp",
    images: [
      { src: "/scenes/shops.webp", time: "day" },
      { src: "/scenes/shops-day-1.webp", time: "day" },
      { src: "/scenes/shops-day-2.webp", time: "day" },
      { src: "/scenes/shops-evening-1.webp", time: "evening" },
      { src: "/scenes/shops-night-1.webp", time: "night" },
      { src: "/scenes/shops-night-2.webp", time: "night" },
      { src: "/scenes/shops-day-3.webp", time: "day" },
      { src: "/scenes/shops-day-4.webp", time: "day" },
      { src: "/scenes/shops-day-5.webp", time: "day" },
      { src: "/scenes/shops-evening-2.webp", time: "evening" },
      { src: "/scenes/shops-night-3.webp", time: "night" },
      { src: "/scenes/shops-night-4.webp", time: "night" },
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
      { src: "/scenes/bus-stop-day-2.webp", time: "day" },
      { src: "/scenes/bus-stop-evening-1.webp", time: "evening" },
      { src: "/scenes/bus-stop-night-1.webp", time: "night" },
      { src: "/scenes/bus-stop-night-2.webp", time: "night" },
      { src: "/scenes/bus-stop-day-3.webp", time: "day" },
      { src: "/scenes/bus-stop-day-4.webp", time: "day" },
      { src: "/scenes/bus-stop-day-5.webp", time: "day" },
      { src: "/scenes/bus-stop-evening-2.webp", time: "evening" },
      { src: "/scenes/bus-stop-night-3.webp", time: "night" },
      { src: "/scenes/bus-stop-night-4.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "train",
    label: "Train",
    image: "/scenes/train.webp",
    images: [
      { src: "/scenes/train.webp", time: "day" },
      { src: "/scenes/train-day-1.webp", time: "day" },
      { src: "/scenes/train-day-2.webp", time: "day" },
      { src: "/scenes/train-day-3.webp", time: "day" },
      { src: "/scenes/train-evening-1.webp", time: "evening" },
      { src: "/scenes/train-night-1.webp", time: "night" },
      { src: "/scenes/train-night-2.webp", time: "night" },
      { src: "/scenes/train-night-3.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "onsen",
    label: "Onsen",
    image: "/scenes/onsen.webp",
    images: [
      { src: "/scenes/onsen.webp", time: "day" },
      { src: "/scenes/onsen-night-1.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "shrine",
    label: "Shrine",
    image: "/scenes/shrine.webp",
    images: [
      { src: "/scenes/shrine.webp", time: "day" },
      { src: "/scenes/shrine-day-1.webp", time: "day" },
      { src: "/scenes/shrine-day-2.webp", time: "day" },
      { src: "/scenes/shrine-day-3.webp", time: "day" },
      { src: "/scenes/shrine-day-4.webp", time: "day" },
      { src: "/scenes/shrine-day-5.webp", time: "day" },
      { src: "/scenes/shrine-evening-1.webp", time: "evening" },
      { src: "/scenes/shrine-evening-2.webp", time: "evening" },
      { src: "/scenes/shrine-night-1.webp", time: "night" },
      { src: "/scenes/shrine-night-2.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "temple",
    label: "Temple",
    image: "/scenes/temple.webp",
    images: [
      { src: "/scenes/temple.webp", time: "day" },
      { src: "/scenes/temple-day-1.webp", time: "day" },
      { src: "/scenes/temple-day-2.webp", time: "day" },
      { src: "/scenes/temple-day-3.webp", time: "day" },
      { src: "/scenes/temple-day-4.webp", time: "day" },
      { src: "/scenes/temple-day-5.webp", time: "day" },
      { src: "/scenes/temple-day-6.webp", time: "day" },
      { src: "/scenes/temple-evening-1.webp", time: "evening" },
      { src: "/scenes/temple-evening-2.webp", time: "evening" },
      { src: "/scenes/temple-evening-3.webp", time: "evening" },
      { src: "/scenes/temple-night-1.webp", time: "night" },
      { src: "/scenes/temple-night-2.webp", time: "night" },
      { src: "/scenes/temple-night-3.webp", time: "night" },
      { src: "/scenes/temple-night-4.webp", time: "night" },
      { src: "/scenes/temple-night-5.webp", time: "night" },
    ],
    credit: CREDIT,
  },
  {
    id: "festival",
    label: "Summer festival",
    image: "/scenes/festival.webp",
    images: [
      { src: "/scenes/festival.webp", time: "evening" },
      { src: "/scenes/festival-night-1.webp", time: "night" },
      { src: "/scenes/festival-night-2.webp", time: "night" },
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
