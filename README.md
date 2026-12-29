# NavGurukul marketing skills

One Claude plugin, `ads-and-copy`, for Google Ads and the pages behind them. It brings together:

| From | What we take | Licence |
| --- | --- | --- |
| [agencystew/claude-skills-google-ads](https://github.com/agencystew/claude-skills-google-ads) (PPC.io) | Every skill, including new ones | Apache-2.0 |
| [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills) (Corey Haines) | `product-marketing`, `copywriting`, `cro` | MIT |
| NavGurukul | `ad-to-page`: the order to use them in, and our own rules | |

Not sure where to start? Ask for `/ads-and-copy:ad-to-page`.

## Install

```
/plugin marketplace add git@github.com:navgurukul/marketing-skills.git
/plugin install ads-and-copy@navgurukul-marketing
```

Then set up the daily update on that computer. On Windows, from a clone of this repo:

```
powershell -ExecutionPolicy Bypass -File scripts\update-laptop.ps1 -Install
```

GitHub Actions updates this repo but can't reach anyone's computer. Claude Code has its own auto-update (`/plugin` >
Marketplaces), but it is switched off in sessions started by the desktop app, so this task does the job instead. It
logs to `~/.claude/marketing-skills-update.log`. New versions load in sessions started after the update.

## How it stays up to date

- `upstream/` holds both projects as git submodules, so the exact commit we use is always on record.
- `plugins/ads-and-copy/skills/` holds real copies of the chosen skills, because plugin installs can't be relied on to
  fetch submodules. `UPSTREAM.json` there says which commit each came from.
- Every day at 06:17 IST, **Update from upstream** fetches both projects, copies what changed, raises the plugin version
  and pushes to `main`. To run it now: `gh workflow run update.yml`.
- An update waits for a person if it adds code that uses the network, files or other programs, instructions such as
  "don't tell the user", hidden characters, a licence change, or if a skill we chose disappears. It goes to the branch
  `upstream-review` with an issue that lists the lines. The other project still updates.

The check catches the obvious things. It is not proof that an update is safe.

## Changing things

- **Take more or fewer skills:** edit `include` or `exclude` in `sources.json`, run `python scripts/sync.py`, commit.
- **Don't edit the copied skills.** The check fails, and the next update would undo it. Put our own rules in
  `skills/ad-to-page/SKILL.md`, or add a new skill folder beside it, and raise `version` in `plugin.json`.
- **After cloning:** `git submodule update --init`.
