// One Audio element for the whole page. The object URL is freed whenever the
// audio is replaced or stopped, so nothing leaks.
// player.mouth is the playing clip's mouth timeline (from X-Mouth), for the avatar.
// onFinish(fn): fn runs when a clip ends or is stopped (stop(), or a new play()).

export function createPlayer() {
  const audio = new Audio();
  let url = null;
  let mouth = [];
  const finishListeners = new Set();

  function finish() {
    for (const fn of finishListeners) fn();
  }

  audio.addEventListener("ended", () => {
    mouth = [];
    finish();
  });

  function stop() {
    const hadClip = url !== null;
    audio.pause();
    mouth = [];
    if (url !== null) {
      URL.revokeObjectURL(url);
      url = null;
    }
    if (hadClip) finish();
  }

  async function play(blob, clipMouth = []) {
    stop(); // halt the current audio and free its object URL first
    url = URL.createObjectURL(blob);
    mouth = clipMouth;
    audio.src = url;
    await audio.play();
  }

  return {
    play,
    stop,
    onFinish: (fn) => finishListeners.add(fn),
    get audio() {
      return audio;
    },
    get mouth() {
      return mouth;
    },
  };
}
