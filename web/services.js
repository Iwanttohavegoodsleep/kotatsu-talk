// The setup-screen service lines, as pure logic: no DOM, so node --test can
// cover them. /api/services gives only short state words; the plain-English
// lines (and what to do) live here and reach the page through textContent.

export const VOICE_LOG = "~/.cache/japanese-tutor/voicevox.log";
export const OLLAMA_LOG = "~/.cache/japanese-tutor/ollama.log";

const CLOUD_SUGGESTION = " You can also pick Cloud: press Change below.";

// One line for one service: the dot colour ("ok" / "starting" / "problem"),
// the text, and the Start button label (null = no button). For the local
// line's no_model state, `model` is the configured model name the server
// reports in /api/services; without it the line falls back to plain wording.
export function serviceLine(name, state, cloudAvailable = false, model = null) {
  if (name === "voice") {
    switch (state) {
      case "ok":
        return { dot: "ok", text: "Voice engine is on", button: null };
      case "starting":
        return { dot: "starting", text: "Starting the voice engine…", button: null };
      case "off":
        return { dot: "problem", text: "Voice engine is off", button: "Start voice" };
      case "not_installed":
        return {
          dot: "problem",
          text: "Voice engine isn't installed. Download it once: see README → VOICEVOX.",
          button: null,
        };
      case "failed":
        return {
          dot: "problem",
          text: `The voice engine couldn't start. Check the log at ${VOICE_LOG}, then press Start voice again.`,
          button: "Start voice",
        };
      default:
        return { dot: "starting", text: "Checking the voice engine…", button: null };
    }
  }
  // local_llm
  const cloud = cloudAvailable && state !== "ok" && state !== "starting" ? CLOUD_SUGGESTION : "";
  switch (state) {
    case "ok":
      return { dot: "ok", text: "Local model is on", button: null };
    case "starting":
      return { dot: "starting", text: "Starting the local model…", button: null };
    case "off":
      return { dot: "problem", text: `Local model is off${cloud}`, button: "Start local model" };
    case "not_installed":
      return {
        dot: "problem",
        text: `Local model isn't installed. Install Ollama once: see README.${cloud}`,
        button: null,
      };
    case "no_model": {
      const pull =
        typeof model === "string" && model ? `ollama pull ${model}` : "ollama pull <your TUTOR_MODEL>";
      return {
        dot: "problem",
        text: `The tutor model isn't downloaded yet. Download it once: ${pull}.${cloud}`,
        button: null,
      };
    }
    case "failed":
      return {
        dot: "problem",
        text: `The local model couldn't start. Check the log at ${OLLAMA_LOG}, then press Start local model again.${cloud}`,
        button: "Start local model",
      };
    default:
      return { dot: "starting", text: "Checking the local model…", button: null };
  }
}

// A line shows only when it needs the learner: never when all is well, and the
// local model's line never while Cloud is chosen (its state doesn't matter then).
export function showsLine(name, state, provider) {
  if (!state || state === "ok") return false;
  return name === "voice" || provider === "local";
}

export function allOk(services) {
  return !!services && services.voice === "ok" && services.local_llm === "ok";
}
