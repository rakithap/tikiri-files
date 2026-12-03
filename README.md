# Tikiri promo files

The small JSON files the Tikiri apps (2.0 and later) read once a day to decide which
"News from Tikiri" blocks to show on the home screen. Served by GitHub Pages from this
repository. The schema and the runbook are in `Tikiri-2.0-Hub-Promos-Spec.md` in the
Tikiri working folder.

- `promos-v2.json` is what release builds read.
- `promos-v2-staging.json` is what debug builds read, so a change can be seen on the
  simulator or the emulator first.
- `tools/check_promos.py` is a copy of the checker in the iOS repository. It runs on every
  push; a file that would not decode in the apps fails the check.

To change a block: edit the file, run `python3 tools/check_promos.py promos-v2.json`, commit
and push. GitHub Pages serves the new file within a few minutes, and each app picks it up on
its next daily check after that. To take a block down, set its `enabled` to `false` or move
its `end` date into the past. A slot with no `end` never shows.

The files are public, which is fine: they hold nothing but the words and links on the cards.
