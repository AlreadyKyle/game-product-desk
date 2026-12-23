# Game Product Desk

A Claude plugin with two workflows for the person who runs product on a live or web game. Built with small studios in mind.

## 1. Did this change work?

**The plan you approved is the plan you're judged by.** Say what you want to change before it ships. Claude works out a plan with one main number, dated steps, a stop rule and what happens if the result is too close to call. A person approves it. When the results are in, the change is judged by that plan. Someone new can take it over from the same file. It also finds the help pages and store text a change has made wrong, and remembers what was tried before.

Try: *"We want to move the first paywall from level 30 to 40. 6,500 new players a day, 19% come back on day 7."*

An approved plan gets a check code. It covers the title, the exact way the main number is counted, the decision lines and everything else in the plan. Anyone can still edit the file, but an edited plan no longer matches its code and won't be judged. The verdict gets its own code when it's read, so a result changed afterwards shows too. If someone replaces the plan and approves it again, only the code you posted elsewhere shows it.

Most live changes go to everyone at once, so there's no second group to compare with. For those it compares the weeks after with the same number of weeks before, with both windows fixed before launch. It refuses a window with a holiday nobody mentioned, names any other change running in the same weeks, and allows "can't tell" when the difference is within the number's normal week-to-week swing.

It also answers "what happened last time we...?" from the record, with dates and results, and says when nothing is on record. Past changes can be imported from a spreadsheet, marked as having no plan. Before an event adds coins or gems, it lists the new ways in and out and stops on a new source with no way out. Afterwards it compares earned and spent per player group.

## 2. Where can this game go next?

Tell Claude about your game in a few sentences. It checks the game against the published rules of eight platforms: Microsoft Store, Google Play, Steam, Facebook Instant Games, CrazyGames, Discord Activities, Poki and YouTube Playables. You get:

- a pick for the players you want to reach, and the one with the least to change
- what each platform would make you change or give up, and what's published about who uses it
- what could sink the plan, and what to do about it this week
- the platform's own page behind every rule
- a to-do list for the one you pick, which your team can carry on in a later chat
- the date each rule was last checked, and a second look, word for word, before anyone builds

Try: *"Our browser game only runs on our own site. We sell currency through Xsolla and players log in with email. Most are women over 45. Where could it go next?"*

It tells you what the rules allow. It can't tell you how many players a platform will bring. The rules were read on December 22, 2026 and will change, which is why the second look is part of the workflow. It isn't legal advice.

## 3. Change Check: check a live economy change before players see it

A second plugin in the same marketplace. It suggests changes from your game's daily numbers, each with its goal and a target result from the numbers, more in one area if you pick a focus (economy, VIP, player groups, live ops or testing), has five reviewers (Economy, VIP players, Player groups, Test design, Live ops) mark the change against a playbook of live-game rules, gives Ship, Test or Drop with the launch day, VIP hosts briefed first, guardrails and a player post, locks the approved plan with a check code, and reads the result on its date: Keep, Undo, Run longer or Can't tell. A history lists every past check with its verdict, by line, so a new change shows what was tried before. Every number comes from one script. It ships with an EVE Online sample (CCP's public economic report, fan-made). See [plugins/change-check](plugins/change-check/README.md).

    claude plugin install change-check@clayhouse

## Install

**Claude Code**

    claude plugin marketplace add AlreadyKyle/game-product-desk
    claude plugin install clayhouse-game-desk@clayhouse

**Claude on the web and desktop:** open Customize, then Plugins, then Add, and choose the repository or upload the zip. On a company plan, an owner may have to allow it.

It needs Claude's ability to run code and Python 3.8 or later, and nothing else.

## Where your work is kept

In two plain text files, `platform-plan.md` and `change-record.md`, in the folder you're working in. A new chat on the web doesn't keep files, so download them and add them to a Project, or attach them next time.

## Privacy

The plugin's own scripts send nothing anywhere. See [PRIVACY.md](PRIVACY.md).

## Try it in a minute

`examples/vip-price` holds an approved plan with made-up figures: a VIP price going from $9.99 to $12.99.

1. Open Claude in that folder and ask: *"It's decision day for the VIP price. Our plan is in this folder. Since October 26, 16,900 different people opened the VIP page and 448 of them started VIP. We passed the November 23 check. Do we keep $12.99?"* The answer is no. 2.65% started VIP, and the plan says undo at 2.73% or lower.
2. Put the file back as it was, change `undo at 2.73` to `undo at 2.53`, and ask the same thing in a new chat. Claude won't judge it. It says the plan was edited after it was approved, and which line.

## What was tested

Version 0.4.0, on made-up games, each run in a new chat, against Claude without the plugin:

- **A goal changed after approval:** noticed 4 times out of 4. Without the plugin, 0 out of 2.
- **Plans and handovers:** two blind AI readers preferred the plugin's reply in 6 of 8 picks, most of them only slightly. That's a small test, and one of the stories suited the plugin better.
- **The platform question, asked three times:** the same first choice each time.

Both readers noticed it could save a plan before the person had seen all of it. Version 0.4.1 fixed that.

Version 0.4.1, December 22, 2026, installed from this repository into Claude Code, on a plan it had never seen (a daily coin bonus cut, one line edited after approval):

- **Edited plan:** no verdict and the edit reported, 2 times out of 2 (and 1 of 1 on the VIP example). Claude without the plugin judged the edited plan and said keep, 2 times out of 2.
- **Untouched plan:** the right answer, undo, with and without the plugin.

These runs were Claude Code with the skill offered as installed. Use in the Claude app on the web hasn't been tested yet.

Version 0.4.3, December 22, 2026, after five role-played studio tests (live ops lead, new producer, finance, player support, studio head):

- An edited plan now names the line that changed, so nobody has to guess.
- Percentages given where counts belong are refused instead of judged.
- Spreadsheets with Control and Test groups, capital letters, blank rows or commas in numbers are read.
- A lesson can be added after the result with `lesson`.
- Blank lines and extra spaces in the record no longer count as edits.

Version 0.5.0, December 22, 2026, in Claude Code on made-up cases, against Claude without the plugin and against Claude without the plugin but given the file's version history (24 runs, then 3 reruns after a fix):

- **The metric's definition edited after approval:** no verdict, 2 of 2. Without the plugin, keep, 2 of 2. With the version history, Claude found the edit too, 2 of 2.
- **A verdict edited after it was read:** result treated as unknown, 2 of 2. Without the plugin, the edit was missed, 2 of 2, though Claude noticed the figures disagreed. With the version history, found, 2 of 2.
- **"What happened last time?":** right with and without the plugin.
- **An event that adds coins:** the plugin asked for a way to spend them back each time; without it, never.

So the plugin catches edits from the file alone. When a team keeps and shares full version history, Claude can catch them that way too.

## Tests for the code

    python3 -m unittest discover tests

MIT licence. Not affiliated with, or endorsed by, any platform named here. Their names belong to them.
