# Typasya

Typasya is a terminal typing app with 1,008 offline passages from Srila Prabhupada’s books and timed word sprints. It opens in Quote mode with punctuation enabled and displays each passage’s reference while you type.

## Install from the terminal

**macOS and Linux** (Apple silicon or Intel on macOS, x86-64 on Linux)

```sh
sh -c 'set -e; url=https://raw.githubusercontent.com/matsya-dev/typasya/main/install.sh; if command -v curl >/dev/null; then installer=$(curl -fsSL "$url"); else installer=$(wget -qO- "$url"); fi; sh -c "$installer"' && export PATH="$HOME/.local/bin:$PATH"
```

**Windows PowerShell** (64-bit Windows)

```powershell
& ([scriptblock]::Create((Invoke-RestMethod 'https://raw.githubusercontent.com/matsya-dev/typasya/main/install.ps1' -ErrorAction Stop)))
```

Type `typasya` to start. The installers download the latest standalone build and add its folder to your user PATH. Run the same command again to update.

If you already use [uv](https://docs.astral.sh/uv/guides/tools/), you can also install the wheel from the release.

## Portable downloads

Download the archive for your operating system from GitHub Releases and extract it. Open a terminal in the extracted folder and run `./typasya` on macOS or Linux, or `.\typasya.exe` in PowerShell on Windows. On macOS, choose the archive for Apple silicon or Intel. The macOS builds do not have Developer ID signing or notarization.

To run from source, use Python 3.11 or later with curses support. On Windows, install `windows-curses` with `python -m pip install windows-curses` first. Run `python typasya` from the project folder.

## Controls

| Key | Action |
| --- | --- |
| Ctrl+Q | Switch between Quote mode and timed sprints before typing or after finishing |
| Ctrl+P | Toggle punctuation and capitalization, then restart the current attempt |
| Ctrl+R | Retry the current quote while typing or from the results screen |
| Tab | Pick the next quote or restart the sprint |
| 1, 2, 3 | Select a 15-, 30-, or 60-second sprint |
| Ctrl+C | Quit |

Use `--duration 15`, `--duration 30`, or `--duration 60` to start directly in Sprint mode.

Sprints mix everyday English with Krishna consciousness vocabulary. Turning on punctuation adds capitals and marks to randomly selected words.

Completed attempts show your personal-best WPM. Typasya saves records locally, with separate records for Quote mode and each sprint duration, and for punctuation on or off.

## Passage credits

The collection draws from *Bhagavad-gita As It Is*, *Srimad-Bhagavatam*, *Sri Caitanya-caritamrta*, and *The Nectar of Devotion*. Passage text courtesy of The Bhaktivedanta Book Trust International, Inc. Used with permission.
