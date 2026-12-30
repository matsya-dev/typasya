#!/bin/sh
set -eu

case "$(uname -s):$(uname -m)" in
    Darwin:arm64) platform=macos-arm64 ;;
    Darwin:x86_64) platform=macos-x64 ;;
    Linux:x86_64) platform=linux-x64 ;;
    *) printf 'Typasya has no standalone build for this platform.\n' >&2; exit 1 ;;
esac

bin="$HOME/.local/bin"
mkdir -p "$bin"
if [ -d "$bin/typasya" ]; then
    printf 'Cannot install over the directory %s/typasya.\n' "$bin" >&2
    exit 1
fi

temp=$(mktemp -d "$bin/.typasya-install.XXXXXX")
trap 'rm -rf "$temp"' 0
trap 'exit 1' HUP INT TERM
url="https://github.com/matsya-dev/typasya/releases/latest/download/typasya-$platform.tar.gz"
if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$url" -o "$temp/typasya.tar.gz"
else
    wget -qO "$temp/typasya.tar.gz" "$url"
fi
tar -xzf "$temp/typasya.tar.gz" -C "$temp" typasya
chmod +x "$temp/typasya"
"$temp/typasya" --help >/dev/null
mv -f "$temp/typasya" "$bin/typasya"

setup_path() {
    profile=$1
    line='case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) export PATH="$HOME/.local/bin:$PATH";; esac'
    if ! grep -Fqx "$line" "$profile" 2>/dev/null; then
        printf '\n# Typasya launcher\n%s\n' "$line" >> "$profile"
    fi
}

shell=${SHELL:-sh}
case "${shell##*/}" in
    zsh) setup_path "${ZDOTDIR:-$HOME}/.zshrc" ;;
    bash)
        setup_path "$HOME/.bashrc"
        if [ -f "$HOME/.bash_profile" ]; then
            setup_path "$HOME/.bash_profile"
        elif [ -f "$HOME/.bash_login" ]; then
            setup_path "$HOME/.bash_login"
        else
            setup_path "$HOME/.profile"
        fi ;;
    fish) "$shell" -c 'fish_add_path --universal --move "$HOME/.local/bin"' ;;
    *) setup_path "$HOME/.profile" ;;
esac
printf 'Installed Typasya at %s/typasya.\n' "$bin"
