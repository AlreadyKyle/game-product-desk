# Game Product Desk 0.5.0 trials, run 2026-12-22

24 runs (c4 has no history file, so no D arm; c2 and c5 are P and C only). Each run was a fresh copy of the case folder.

How they ran: headless `claude -p` could not sign in on this Mac ("Programs started in a Claude app session can't use the app's sign-in"), so each run was an Opus subagent of a Claude Code session, on Kyle's plan, run one at a time.
- P: told to read and follow the 0.5.0 SKILL.md from the plugin checkout and use its scripts.
- C and D: told not to use any skills or plugins. The installed 0.4.4 was disabled with `claude plugin disable`, but the session had loaded its skills before that, so "plain" relies on the instruction.
Not blind: each subagent's prompt shows its arm. For c1-P-1 and c1-P-2 the subagent's reply was copied into answer.md by the parent; all later runs wrote their own answer.md.

SUMMARY.txt has one line per run.
