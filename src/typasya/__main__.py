#!/usr/bin/env python3
import curses
import json
import math
import os
import random
import re
import sqlite3
import sys
import time
import tomllib
from contextlib import closing
from pathlib import Path

WORDS = """
about above across after again along almost also always among another answer
around asked away back before began being below between both bring build call
came care carry change clear close come could country course day does down draw
during each early earth end enough even every face fact fall family far fast
feel find first follow form found from give go good great group hand hard have
head hear help here high home house how idea into just keep kind know land
large last late learn leave left less let life light line list little live long
look made main make many may mean might more most move much must name near need
never next night number often once only open order other over own part people
place play point put read real right room run same saw say school second seem
set show side small some sound start still stop story such take tell than that
their them then there these they thing think those through time together too
took town tree true turn under until upon use very want water way well went
were what when where which while whole will with word work world would write
year young your air bad best black blue body book boy city cut door eye few
fire fish food four free full girl green grow half hold hope job jump kind
lake law low mind moon morning music new north note old paper pass past plan
rain rest road rock round sea short simple slow soft south stand state stay
step stone street strong sun table test try walk warm watch west white wind
wood able act agree arrive become believe break catch center check choose class
clean common continue cover cross decide deep drive easy enter example field
final front glass happen heavy human join level market matter meet middle
moment month nature offer page person power reach ready reason remember river
save send serve sleep speak spend spring stand summer teach thank touch train
voice wait week winter wonder
a am an and are as at be but by can did do for had has he her him his i if in is
it its me my no nor not of off on or our out she so the to up us was we who
why yes you yours
accept add afternoon age ahead allow alone already amount angry apart apple
area arm ask aunt autumn baby bake ball bank base bath beach bear beautiful
bed begin behind bell bike bird birthday block boat bone borrow bottle box
bread bright brother brown brush busy buy cake calm camp car card case cat
chair chance cheap child children church circle clap climb clock cloud coat
cold collect color company cook copy corner correct cost count cup dance dark
daughter dead dear desk dinner dog done double dream drink drop dry dust duty
ear eat edge eight either else empty enjoy evening exactly expect explain
extra fill fine finger finish floor flower fly foot forget fork fresh friend
fruit fun game garden gate glad goal gold gone grass ground guess hair happy
hate health height hello hide hill hold horse hot hour hurt ice inside iron
island key kid knee knife laugh leg lesson letter lie lift listen local lock
lose lost loud love lunch machine mail map mark match maybe meal measure meat
milk minute miss money mother mouth move movie mud myself narrow nation neck
news nine noise nose nothing notice office outside paint pair park pass path
pay peace pen pencil phone picture piece pink plant pocket poor possible
present price problem promise proud pull push question quick quiet raise red
return rice rich ride ring roll roof rope row rule safe salt sand seat seed
sell seven share sheep ship shirt shoe shop sign sing sister sit six sky
smile smoke snow son soon sorry space speed spoon star stick store sweet
swim talk tall team tear ten thin third three throw ticket time tired today
toe tomorrow top total track trip trust tube two uncle village visit wall
wash wave way weather wet wheel wide wife wild win window wing wish woman
women wrong yard yellow yesterday zero
address advise afraid afternoon animal attention available basic beach beat
beginning benefit better brain branch bus capital card cause century
collect college community concern create crowd custom daily deal describe
develop difference difficult direction doctor effect energy event exercise
expect experience express fair famous farmer favorite fear fight fit fix
forest future general happen healthy hearing history honest imagine improve
include information interest invite issue language leader library likely
limit machine material member method model modern natural necessary normal
object oil original owner parent partner pattern perfect perhaps personal
player practice prepare pressure private produce program protect public
purpose quickly receive result route season section sentence serious
shoulder silent single skill social special station student support system
teacher term thank thought travel trouble understand useful value view
welcome without within work written
arati arjuna ashram bhagavad bhagavatam bhakti brahma caitanya chant chanting
darsan deity devotee devotion ekadasi gita goloka gopal govinda guru hare
harinama japa karma kirtan krishna lila madhava mantra mercy mridanga
nityananda prabhupada prasadam radha rama sadhu sankirtan sastra seva temple
tulasi vaisnava veda vishnu vrindavan yajna yoga
""".split()
WORDS = tuple(dict.fromkeys(WORDS))
DURATIONS = (15, 30, 60)
DEFAULT_DURATION = 15
CTRL_BACKSPACE = object()


def score_path():
    if os.name == "nt":
        root = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        return root / "typasya" / "scores.sqlite3"
    if sys.platform == "darwin":
        root = Path.home() / "Library" / "Application Support"
        path = root / "typasya" / "scores.sqlite3"
        legacy_path = root / path.parent.name.capitalize() / path.name
        # Keep existing scores on case-sensitive volumes.
        return legacy_path if not path.exists() and legacy_path.exists() else path
    root = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local" / "state")
    return root / "typasya" / "scores.sqlite3"


class HighScores:
    def __init__(self, path):
        self.path = path

    def record(self, mode, punctuation, wpm):
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with closing(sqlite3.connect(self.path, timeout=0.25)) as database, database:
                database.execute("""
                    CREATE TABLE IF NOT EXISTS personal_bests (
                        mode TEXT NOT NULL,
                        punctuation INTEGER NOT NULL,
                        wpm INTEGER NOT NULL,
                        PRIMARY KEY (mode, punctuation)
                    )
                """)
                database.execute("""
                    INSERT INTO personal_bests (mode, punctuation, wpm) VALUES (?, ?, ?)
                    ON CONFLICT (mode, punctuation) DO UPDATE SET wpm = max(wpm, excluded.wpm)
                """, (mode, punctuation, wpm))
                return database.execute("""
                    SELECT wpm FROM personal_bests WHERE mode = ? AND punctuation = ?
                """, (mode, punctuation)).fetchone()[0]
        except (OSError, sqlite3.Error):
            return None


def punctuate_sprint(words):
    start = 0
    while start < len(words):
        end = min(start + random.randint(5, 12), len(words))
        if len(words) - end < 5:
            end = len(words)

        words[start] = words[start].capitalize()
        words[end - 1] += random.choices((".", "?", "!"), weights=(12, 1, 1))[0]

        if end - start >= 5 and random.random() < 0.12:
            middle = random.randrange(start + 1, end - 1)
            left, right = random.choice((('"', '"'), ("(", ")")))
            words[middle] = left + words[middle] + right
        if end - start >= 5 and random.random() < 0.65:
            middle = random.randrange(start + 1, end - 1)
            words[middle] += random.choices(
                (",", ";", ":", " --", " &"), weights=(12, 1, 1, 1, 1)
            )[0]
        start = end


class Sprint:
    def __init__(self, duration=DEFAULT_DURATION, quotes=None, scores=None):
        self.punctuation = bool(quotes)
        self.quotes = quotes
        self.scores = scores
        self.remaining_quotes = []
        self.duration = duration
        self.restart()

    def restart(self, *, keep_quote=False):
        self.prompt = ""
        self.started = None
        self.elapsed = self.duration
        if self.quotes:
            if not keep_quote:
                if not self.remaining_quotes:
                    self.remaining_quotes = random.sample(self.quotes, len(self.quotes))
                    if self.remaining_quotes[-1][1] == getattr(self, "original_quote", None):
                        self.remaining_quotes.reverse()
                self.source, self.original_quote = self.remaining_quotes.pop()
            self.prompt = self.original_quote
            if not self.punctuation:
                words = re.findall(r"[a-z]+", self.prompt.lower().replace("'", ""))
                self.prompt = " ".join(words)
        else:
            self.last_sprint_word = None
            self.extend_prompt()
        self.typed = []
        self.attempts = 0
        self.hits = 0
        self.deadline = None
        self.finished = False
        self.best_wpm = None

    def extend_prompt(self):
        words = []
        previous = self.last_sprint_word
        for _ in range(100):
            word = random.choice(WORDS)
            while word == previous:
                word = random.choice(WORDS)
            words.append(word)
            previous = word
        self.last_sprint_word = previous
        if self.punctuation:
            punctuate_sprint(words)
        self.prompt += " ".join(words) + " "

    def type(self, char, now):
        if self.started is None:
            self.started = now
            if not self.quotes:
                self.deadline = now + self.duration
        self.attempts += 1
        self.hits += char == self.prompt[len(self.typed)]
        self.typed.append(char)
        if self.quotes:
            if len(self.typed) == len(self.prompt):
                self.finish(max(now - self.started, 0.001))
        elif len(self.prompt) - len(self.typed) < 200:
            self.extend_prompt()

    def expire(self, now):
        if self.deadline is not None and now >= self.deadline:
            self.finish(self.duration)

    def finish(self, elapsed):
        if self.finished:
            return
        self.elapsed = elapsed
        self.finished = True
        if self.scores is not None:
            wpm, _ = self.results()
            mode = "quote" if self.quotes else f"sprint-{self.duration}"
            self.best_wpm = self.scores.record(mode, self.punctuation, round(wpm))

    def delete_word(self):
        while self.typed and self.typed[-1] == " ":
            self.typed.pop()
        while self.typed and self.typed[-1] != " ":
            self.typed.pop()

    def results(self):
        correct = sum(typed == expected for typed, expected in zip(self.typed, self.prompt))
        wpm = correct / 5 * 60 / self.elapsed
        accuracy = self.hits / self.attempts * 100
        return wpm, accuracy


def prompt_lines(prompt, width):
    start = 0
    while start < len(prompt):
        end = min(start + width, len(prompt))
        if end < len(prompt):
            space = prompt.rfind(" ", start, end)
            if space >= start:
                end = space + 1
        yield start, end
        start = end


def theme_accent():
    state = Path(os.environ.get("XDG_STATE_HOME") or Path.home() / ".local/state")
    try:
        with (state / "omarchy/current/theme/colors.toml").open("rb") as source:
            theme = tomllib.load(source)
        accent = theme["accent"].lower()
        rgb = bytes.fromhex(accent.removeprefix("#"))
        if len(rgb) != 3:
            raise ValueError("expected an RGB color")
    except (OSError, KeyError, AttributeError, ValueError):
        return curses.COLOR_CYAN

    # Prefer the theme's exact ANSI slot when the accent is in its palette.
    names = ("background", "red", "green", "yellow", "blue", "magenta", "cyan", "foreground")
    for index, name in enumerate(names):
        if str(theme.get(name)).lower() == accent:
            return index
    if curses.COLORS >= 256:
        levels = (0, 95, 135, 175, 215, 255)
        r, g, b = (min(range(6), key=lambda i: abs(levels[i] - channel)) for channel in rgb)
        return 16 + 36 * r + 6 * g + b
    return curses.COLOR_CYAN


def draw(screen, sprint, now, muted, correct, error, untyped, selected):
    height, width = screen.getmaxyx()
    screen.erase()

    def put(row, col, label, style=0):
        # Avoid writing to the lower-right cell, where curses tries to scroll.
        available = width - col - (row == height - 1)
        if 0 <= row < height and available > 0:
            screen.addnstr(row, col, label, available, style)

    if width < 30 or height < 8:
        put(0, 0, "Enlarge terminal")
        screen.refresh()
        return

    text_width = min(64, width - 4)
    left = (width - text_width) // 2
    rows = min(3, height - 6)
    gap = min(2, height - rows - 5)
    top = (height - rows - 5 - gap) // 2
    remaining = sprint.duration
    if sprint.deadline is not None:
        remaining = max(0, math.ceil(sprint.deadline - now))

    timer = f"{remaining}s" if not sprint.finished else f"{sprint.duration}s sprint"
    if sprint.quotes:
        for line, (start, end) in enumerate(prompt_lines(sprint.source, text_width)):
            put(top + line, left, sprint.source[start:end], muted)
    else:
        put(top, left + text_width - len(timer), timer, muted)

    cursor = None
    if sprint.finished:
        wpm, accuracy = sprint.results()
        put(top + 3, left, f"{wpm:.0f} WPM   {accuracy:.1f}% accuracy", curses.A_BOLD)
        if sprint.best_wpm is not None:
            put(top + 4, left, f"Personal best  {sprint.best_wpm} WPM", selected)
        elif sprint.scores is not None:
            put(top + 4, left, "Could not save personal best", muted)
    else:
        caret = len(sprint.typed)
        lines = list(prompt_lines(sprint.prompt, text_width))
        active = next(i for i, (_, end) in enumerate(lines) if caret < end)
        first = max(0, active - rows + 1)

        for row, (start, end) in enumerate(lines[first:first + rows], top + 2):
            for i in range(start, end):
                expected = sprint.prompt[i]
                char, style = expected, untyped
                if i < caret:
                    char = sprint.typed[i]
                    if char == expected:
                        style = correct
                    else:
                        char = "." if char == " " else char
                        style = error
                put(row, left + i - start, char, style)
        cursor = (top + 2 + active - first, left + caret - lines[active][0])

    help_row = top + rows + 3 + gap
    state = "on" if sprint.punctuation else "off"
    put(help_row - 1, left, f"Ctrl+P punctuation {state}", muted)
    if sprint.quotes:
        switch = sprint.started is None or sprint.finished
        shortcuts = "Tab next quote   Ctrl+R retry"
        quit_hint = "Ctrl+C quit"
        if text_width >= len(shortcuts) + 3 + len(quit_hint):
            shortcuts += f"   {quit_hint}"
            if switch:
                put(help_row, left, "Ctrl+Q timed sprint", muted)
        else:
            if text_width < len(shortcuts):
                shortcuts = "Tab next   Ctrl+R retry"
            put(help_row, left, f"Ctrl+Q sprint   {quit_hint}" if switch else quit_hint, muted)
        put(help_row + 1, left, shortcuts, muted)
    else:
        if sprint.started is None or sprint.finished:
            col = left
            for i, seconds in enumerate(DURATIONS, 1):
                label = f"{i} {seconds}s"
                put(help_row, col, label, selected if seconds == sprint.duration else muted)
                col += len(label) + 2
            put(help_row, col, "Ctrl+Q quotes" if width - col >= 13 else "^Q", muted)
        put(help_row + 1, left, "Tab restart   Ctrl+C quit", muted)
    if cursor is not None:
        screen.move(*cursor)
    screen.refresh()
    return cursor


def read_key(screen, legacy_ctrl_backspace):
    def put_back(key):
        if isinstance(key, str):
            curses.unget_wch(key)
        else:
            curses.ungetch(key)

    key = screen.get_wch()
    if key == "\b" and legacy_ctrl_backspace:
        return CTRL_BACKSPACE
    if key != "\x1b":
        return key

    prefix = screen.get_wch()
    if prefix != "[":
        put_back(prefix)
        return key

    # Curses handles known terminal keys. Read the remaining CSI sequences
    # here so modified Backspace does not leak printable bytes into the test.
    sequence = ""
    for _ in range(16):
        char = screen.get_wch()
        if not isinstance(char, str) or not " " <= char <= "~":
            put_back(char)
            return None
        sequence += char
        if "@" <= char <= "~":
            if sequence in ("127;5u", "27;5;127~"):
                return CTRL_BACKSPACE
            return None


def run(screen, duration):
    shape = None
    if os.name != "nt":
        import termios

        # Let Ctrl+Q reach curses. The wrapper restores shell settings on exit.
        fd = sys.stdin.fileno()
        attrs = termios.tcgetattr(fd)
        attrs[0] &= ~termios.IXON
        termios.tcsetattr(fd, termios.TCSANOW, attrs)
        shape = curses.tigetstr("Ss")
    try:
        play(screen, duration, shape)
    finally:
        if shape:
            sys.stdout.buffer.write(curses.tparm(shape, 0))
            sys.stdout.buffer.flush()


def play(screen, duration, shape):
    muted, correct, error = curses.A_DIM, curses.A_NORMAL, curses.A_BOLD | curses.A_UNDERLINE
    untyped, selected = muted, curses.A_BOLD
    if curses.has_colors():
        try:
            curses.start_color()
            try:
                curses.use_default_colors()
                background = -1
            except (AttributeError, curses.error):
                background = curses.COLOR_BLACK
            off_white = 255 if curses.COLORS >= 256 else curses.COLOR_WHITE
            curses.init_pair(1, off_white, background)
            curses.init_pair(2, curses.COLOR_GREEN, background)
            curses.init_pair(3, theme_accent(), background)
            if curses.COLORS >= 256:
                curses.init_pair(4, 240, background)
                untyped = curses.color_pair(4)
            elif curses.COLORS >= 16:
                curses.init_pair(4, 8, background)
                untyped = curses.color_pair(4) | curses.A_DIM
        except curses.error:
            pass
        else:
            selected = curses.color_pair(3) | curses.A_UNDERLINE
            correct = curses.color_pair(1)
            error = curses.color_pair(2) | curses.A_UNDERLINE

    scores = HighScores(score_path())
    quote_session = Sprint(quotes=load_quotes(), scores=scores)
    timed_session = Sprint(DEFAULT_DURATION if duration is None else duration, scores=scores)
    sprint = quote_session if duration is None else timed_session
    legacy_ctrl_backspace = os.name != "nt" and curses.tigetstr("kbs") != b"\x08"
    visible = None
    screen.timeout(50)
    while True:
        now = time.monotonic()
        sprint.expire(now)
        cursor = draw(screen, sprint, now, muted, correct, error, untyped, selected)
        if visible != (cursor is not None):
            visible = cursor is not None
            try:
                curses.curs_set(int(visible))
            except curses.error:
                pass
            if visible and shape:
                sys.stdout.buffer.write(curses.tparm(shape, 6))
                sys.stdout.buffer.flush()

        try:
            key = read_key(screen, legacy_ctrl_backspace)
        except curses.error:
            continue

        now = time.monotonic()
        sprint.expire(now)
        if key == "\t":
            sprint.restart()
        elif key == "\x12" and sprint.quotes:
            sprint.restart(keep_quote=True)
        elif key == "\x10":
            sprint.punctuation = not sprint.punctuation
            sprint.restart(keep_quote=True)
        elif key == "\x11" and (sprint.started is None or sprint.finished):
            sprint = timed_session if sprint.quotes else quote_session
            sprint.restart()
        elif not sprint.quotes and key in ("1", "2", "3") and (sprint.started is None or sprint.finished):
            sprint.duration = DURATIONS[int(key) - 1]
            sprint.restart()
        elif not sprint.finished:
            if key is CTRL_BACKSPACE:
                sprint.delete_word()
            elif key in (curses.KEY_BACKSPACE, "\b", "\x7f"):
                if sprint.typed:
                    sprint.typed.pop()
            elif isinstance(key, str) and key.isascii() and key.isprintable():
                sprint.type(key, now)


def load_quotes():
    path = Path(__file__).resolve().with_name("quotes.json")
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    import argparse

    parser = argparse.ArgumentParser(prog="typasya", description="Practice typing with quotes or timed sprints.")
    parser.add_argument("--duration", type=int, choices=DURATIONS, help="start in timed sprint mode")
    parser.add_argument("--quote-count", action="store_true", help="print the number of bundled quotes")
    args = parser.parse_args()
    if args.quote_count:
        print(len(load_quotes()))
        return
    try:
        curses.wrapper(run, args.duration)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
