// One Audio element for the whole page. The object URL is freed whenever the
// audio is replaced or stopped, so nothing leaks.

export function createPlayer() {
  const audio = new Audio();
  let url = null;

  function stop() {
    audio.pause();
    if (url !== null) {
      URL.revokeObjectURL(url);
      url = null;
    }
  }

  async function play(blob) {
    stop(); // halt the current audio and free its object URL first
    url = URL.createObjectURL(blob);
    audio.src = url;
    await audio.play();
  }

  return { play, stop };
}
