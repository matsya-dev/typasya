# Typasya

Typasya is a terminal typing app with 1,008 offline passages from Srila Prabhupada’s books and timed word sprints. It opens in Quote mode with punctuation enabled and displays each passage’s reference while you type.

## Install from the terminal

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) once. Then run the same command in PowerShell, macOS Terminal, or a Linux shell.

```sh
uv tool install https://github.com/matsya-dev/typasya/releases/download/v0.1.1/typasya-0.1.1-py3-none-any.whl
```

If uv reports that its tools directory is missing from PATH, run `uv tool update-shell` and open a new terminal. Type `typasya` to start. To uninstall, run `uv tool uninstall typasya`.

## Portable downloads

Download the archive for your operating system from GitHub Releases and extract it. Open a terminal in the extracted folder and run `./typasya` on macOS or Linux, or `.\typasya.exe` in PowerShell on Windows. On macOS, choose the archive for Apple silicon or Intel. The macOS builds do not have Developer ID signing or notarization.

To run from source, use Python 3.11 or later with curses support. On Windows, install `windows-curses` with `python -m pip install windows-curses` first. Run `python typasya` from the project folder.

## Controls

| Key | Action |
| --- | --- |
| Ctrl+Q | Switch between Quote mode and timed sprints before typing or after finishing |
| Ctrl+P | Toggle punctuation and capitalization, then restart the current attempt |
| Tab | Pick the next quote or restart the sprint |
| 1, 2, 3 | Select a 15-, 30-, or 60-second sprint |
| Ctrl+C | Quit |

Use `--duration 15`, `--duration 30`, or `--duration 60` to start directly in Sprint mode.

Sprints mix everyday English with Krishna consciousness vocabulary. Turning on punctuation adds capitals and marks to randomly selected words.

## Passage credits

The collection draws from *Bhagavad-gita As It Is*, *Srimad-Bhagavatam*, *Sri Caitanya-caritamrta*, and *The Nectar of Devotion*. Passage text courtesy of The Bhaktivedanta Book Trust International, Inc. Used with permission.
