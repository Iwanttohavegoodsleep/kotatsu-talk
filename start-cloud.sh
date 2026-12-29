#!/usr/bin/env bash
# Starts Kotatsu Talk with the cloud model (Google Gemini).
# The first time, it asks for your API key and saves it outside the project.
#   ./start-cloud.sh             start the app
#   ./start-cloud.sh --new-key   enter a different key, then start the app
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

file="${XDG_CONFIG_HOME:-$HOME/.config}/japanese-tutor/cloud.env"

# No file yet, or one that still has the example text or no key: ask for the key.
if [[ "${1:-}" == "--new-key" ]] || ! grep -qsE '^export TUTOR_CLOUD_API_KEY=.' "$file" ||
  grep -qE '^export TUTOR_CLOUD_API_KEY=("?your-key-here"?|""|'"''"')$' "$file"; then
  echo "Copy your key from https://aistudio.google.com/apikey"
  read -rsp "Paste it here (it stays invisible), then press Enter: " key
  echo
  key="${key//[[:space:]]/}"
  if [[ -z "$key" ]]; then
    echo "No key entered, so nothing was saved. Run this again." >&2
    exit 1
  fi

  # The key goes to curl through stdin, so it never shows in the process list.
  code=$(printf 'header = "Authorization: Bearer %s"\n' "$key" |
    curl -s -m 15 -o /dev/null -w '%{http_code}' -K - \
      "https://generativelanguage.googleapis.com/v1beta/openai/models") || true
  case "$code" in
    200) echo "The key works." ;;
    400 | 401 | 403)
      echo "Google refused this key, so nothing was saved. Copy it again and rerun this." >&2
      exit 1 ;;
    *) echo "Couldn't check the key (answer: ${code:-none}). Saving it anyway." ;;
  esac

  mkdir -p "$(dirname "$file")"
  (
    umask 077 # only you can read the file
    {
      echo 'export TUTOR_CLOUD_BASE_URL="https://generativelanguage.googleapis.com/v1beta/openai/"'
      printf 'export TUTOR_CLOUD_API_KEY=%q\n' "$key"
      echo 'export TUTOR_CLOUD_MODEL="gemini-3.6-flash"'
    } > "$file.new"
  )
  mv "$file.new" "$file"
  echo "Saved in $file"
fi

# shellcheck disable=SC1090
source "$file"
echo "Open http://127.0.0.1:8000 and choose Cloud under Tutor model. Press Ctrl+C here to stop."
exec uv run japanese-tutor
