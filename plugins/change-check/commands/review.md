---
description: Have the five agents mark up the sheet, then accept or reject each mark with an optional why
argument-hint: "[path to sheet, default .change-check/sheet.json]"
---

Use the change-check skill.

1. Read the sheet. Run `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" lines --data <folder> --as-of <sheet today> --find "<entry>"`, `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" size --data <folder> --sheet <sheet>` and `python3 "${CLAUDE_PLUGIN_ROOT}/skills/change-check/scripts/check.py" decide --data <folder> --sheet <sheet>` once, so every agent quotes the same numbers. Give all three outputs to every agent.
2. Start the five agents at the same time, each with the sheet, the three outputs and `${CLAUDE_PLUGIN_ROOT}/skills/change-check/references/playbook.md`: **economy**, **vip-players**, **player-groups**, **test-design**, **live-ops**. Each returns at most 3 marks. Where agents don't load (claude.ai chat), do the five reviews yourself, one at a time, each by the brief in `${CLAUDE_PLUGIN_ROOT}/agents/<name>.md`, and say once that the marks come from Claude following those briefs.
3. Show the marks grouped by agent. Put the agents with blocks first, and inside each agent, blocks, then fixes, then notes. Each mark: severity (block, fix or note), the rule id, one line on what breaks, the numbers it rests on, and the edit it suggests. Leave out a mark that says a line will rise or fall with no number in its claim; check.py drops it at decide.
4. Ask the person to answer each block and fix: accept or reject, with an optional why (200 characters at most). Notes need no answer. Say once: a block rejected with a reason goes on the record as overruled; a block rejected with no reason stays open, and the call will be Drop.
5. Apply accepted edits to the sheet. Save every mark with its answer and why to `.change-check/marks.json` as a list of `{"agent", "rule", "severity", "claim", "numbers", "edit", "answer", "why"}`, with `answer` set to accept, reject or note. Accepted edits that have no sheet field go into `undo`, `told` or `why`, whichever fits.
6. Say: next, `/change-check:decide`.
