#!/bin/bash
# ram-rent installer
#
# It runs as you, never as root, and writes only these two places in your home folder:
#   ~/.ram-rent/app          the program, plain Python files you can read
#   ~/.local/bin/ram-rent    a small launcher
# Remove both with:  ram-rent uninstall
#
# Everything is inside one function that is called on the last line. If the download of this script
# is cut in half, nothing runs.
set -eu

stop() { printf '\n  %s\n\n' "$1" >&2; exit 1; }

# Is this a Python of version 3.9 or newer?
good_python() {
  [ -x "$1" ] || return 1
  v=$("$1" -V 2>/dev/null) || return 1
  case "$v" in "Python 3."*) ;; *) return 1 ;; esac
  v=${v#Python 3.}
  [ "${v%%[!0-9]*}" -ge 9 ] 2>/dev/null
}

# On a Mac /usr/bin/python3 opens an install window when Apple's tools are missing, so ask xcode-select first.
find_python() {
  if [ "$(uname -s)" = "Linux" ]; then
    p=$(command -v python3) && good_python "$p" && echo "$p"
    return
  fi
  if /usr/bin/xcode-select -p >/dev/null 2>&1 && good_python /usr/bin/python3; then
    echo /usr/bin/python3
    return 0
  fi
  for p in /opt/homebrew/bin/python3 /usr/local/bin/python3 /Library/Frameworks/Python.framework/Versions/Current/bin/python3; do
    if good_python "$p"; then echo "$p"; return 0; fi
  done
  if command -v uv >/dev/null 2>&1; then
    p=$(uv python find ">=3.9" 2>/dev/null) || p=""
    if [ -n "$p" ] && good_python "$p"; then echo "$p"; return 0; fi
  fi
  return 1
}

install_ram_rent() {
  VERSION="0.1.0"
  SHA256="9712783a5cb40fe8ac982dae267f08c04a2b483f0367b4e9149a8251fffe3104"
  URL="https://github.com/vanthienha199/ram-rent/releases/download/v$VERSION/ram-rent-$VERSION.tar"
  ROOT="$HOME/.ram-rent"
  BIN="$HOME/.local/bin"

  [ -d "${HOME:-}" ] || stop "Your home folder could not be found."
  case "$(uname -s)" in Darwin|Linux) ;; *) stop "This installer works on macOS and Linux." ;; esac
  [ "$(id -u)" -ne 0 ] || stop "Please run this as yourself, without sudo."
  [ ! -L "$ROOT" ] || stop "$ROOT is a link to another place. Please remove the link first."

  PYTHON=$(find_python) || stop "ram-rent needs Python 3.9 or newer, and none was found. Nothing was installed.
  Choose one, then run this installer again:
    On Linux:                         the python3 package of your system
    Apple's own command line tools:   xcode-select --install
    uv, a small Python manager:       https://docs.astral.sh/uv/   and then: uv python install"

  if [ -e "$BIN/ram-rent" ] && ! grep -q '^# ram-rent launcher' "$BIN/ram-rent" 2>/dev/null; then
    stop "$BIN/ram-rent exists and is not ours. Please move it away first."
  fi

  TMP=$(mktemp -d "${TMPDIR:-/tmp}/ram-rent.XXXXXX")
  trap 'rm -rf "$TMP"' EXIT
  if [ -n "${RAM_RENT_FILE:-}" ]; then
    cp "$RAM_RENT_FILE" "$TMP/ram-rent.tar"        # a file you downloaded yourself. The checksum below still applies
  else
    curl -fsSL --proto '=https' --tlsv1.2 -o "$TMP/ram-rent.tar" "$URL" || stop "The download failed. Nothing was installed."
  fi
  if command -v shasum >/dev/null 2>&1; then GOT=$(shasum -a 256 "$TMP/ram-rent.tar"); else GOT=$(sha256sum "$TMP/ram-rent.tar"); fi
  GOT=${GOT%% *}
  [ "$GOT" = "$SHA256" ] || stop "The download does not match its checksum, so it was thrown away. Nothing was installed."

  tar -xf "$TMP/ram-rent.tar" -C "$TMP"
  mkdir -p "$ROOT" "$BIN"
  chmod 700 "$ROOT"
  rm -rf "$ROOT/app"
  mv "$TMP/ram-rent-$VERSION" "$ROOT/app"
  rm -f "$BIN/ram-rent"
  cat > "$BIN/ram-rent" <<LAUNCHER
#!/bin/sh
# ram-rent launcher
exec "$PYTHON" -I "\$HOME/.ram-rent/app/main.py" "\$@"
LAUNCHER
  chmod 755 "$BIN/ram-rent"
  "$BIN/ram-rent" --version >/dev/null || stop "The program was copied but does not start with $PYTHON."

  printf '\n  ram-rent %s is ready.\n\n' "$VERSION"
  printf '  Written:  ~/.ram-rent/app\n            ~/.local/bin/ram-rent\n'
  printf '  Remove:   ram-rent uninstall\n\n'
  case ":$PATH:" in
    *":$BIN:"*) printf '  Start with:  ram-rent\n\n' ;;
    *) printf '  Start with:  ~/.local/bin/ram-rent\n\n'
       printf '  To type just "ram-rent", add this line to ~/.zshrc or ~/.bashrc and open a new window:\n'
       printf '    export PATH="$HOME/.local/bin:$PATH"\n\n' ;;
  esac
}

install_ram_rent "$@"
