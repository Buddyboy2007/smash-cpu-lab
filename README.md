# Smash CPU lab

Tools for Project+ and Super Smash REX running in Dolphin on Linux. Everything works by reading
(and, for the CPU tools, writing) the emulated game memory live through `/proc/<pid>/mem`. Nothing
on the disc or in the game files is patched.

## Match trackers (read-only)
- `pmtracker.py`: follows every Project+ match and appends it to `matches/pm-matches.jsonl`.
  It serves a live stats page (`pmstats.html`) on 127.0.0.1:8777.
- `rextracker.py`: the same for Super Smash REX on 127.0.0.1:8778. It writes to `matches/rex-matches.jsonl`,
  and `rex_kinds.json` maps REX fighter ids to names.
- `rexpush.py`: stages finished REX matches as JSON for the Smash Bros Comp site's shared records.

## Level 9 CPU tools (write to game memory, Level 9 CPUs only)
- `l9buff.py`, `l9turbo.py`: a reaction buff and PM Turbo mode for Project+ Level 9 CPUs.
- `rexl9.py`, `reflex.py`, `recovery.py`: Turbo, reflexes (SDI/DI, shield, out-of-shield options)
  and an off-stage recovery pilot for REX Level 9 CPUs.
- `ganon9.py`, `flamechoke.py`, `puppet.py`: experiments that script a Level 9 Ganondorf directly.
- `mem.py`, `state.py`, `pad.py`: shared helpers for memory access, fighter state and Dolphin pipe input.
  Set `BBOT_TARGET=rex` to attach to REX instead of P+.
- `watch.py`, `turbowatch.py`, `probe.py`, `pin.py`, `aioff.py`, `ptest.py`: recording and debugging aids.

## `systemd/`
These are user units for the trackers and the CPU tools. They expect this folder at `~/pp-ai-work/bbot`
and a virtualenv at `~/pp-ai-work/venv`.

## `site/`
These scripts build the Super Smash REX section of the Smash Bros Comp page. `rex_extract.py` and
`rex_compact.py` turn PMEX REMIX Wiki data into the page's roster. `rex.js` and `rex.css` are the
section's code, and `rex_patch*.py` apply it to the page HTML. They are copies of the working
files in `~/.local/share/smash-bros-comp/rex`. REX data comes from the
[PMEX REMIX Wiki](https://pmexremix.miraheze.org/) (CC BY-SA).

Fan project. Not affiliated with Nintendo.
