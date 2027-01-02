# T-2702 follow-up: do verdicts of other authors' later studies hang on the random numbers? The plan

2 January 2027, written before any program was run for this question. Owner @lebedevilya, with an AI agent.

[T-2702](../seed-audit/README.md) by @Danikanik asked this for every published command on main at `bc7f460bc`. Our [#5784](https://github.com/DenisSergeevitch/whales2human/pull/5784) asks it for the studies that we wrote after that. This is the other half: studies by other authors added since 24 December 2026. The words, windows and classes are those of #5784.

## Which studies

Counted on commit `1a41db49804f55dfccce705b48296a045ff55493` of main. The count of every step is printed and kept.

1. **New programs.** Every `.py` file under `experiments/` that is in the tree of that commit and not in the tree of `30b3fe95ea4aebfe6807cb1435a197a4b825eed7`, the last commit of main before 24 December 2026 00:00 UTC.
2. **Of other authors.** The author of a file is the git author name of the oldest commit that added this path (`git log --reverse --no-renames --diff-filter=A`). Files of the author "Ilya Lebedev" are ours and are left out.
3. **Study.** The first folder below `experiments/`. A file directly in `experiments/` is its own study.
4. **Random numbers.** Keep a study if one of these files draws, by the function `drawing()` of [audit.py](../seed-audit/audit.py): it names `random`, `default_rng`, `RandomState`, `random_state` or `rng` in its text, or imports or names a program that does.
5. **Published command.** Keep a study if such a program has a command in a code block of a tracked page, as found by `blocks()` of [fault-audit/audit.py](../fault-audit/audit.py) (#2032 by @sergey-nechaev). Programs whose path or arguments name a test, a power run or a self-test are left out, as in T-2702 (`SKIP` of audit.py).
6. **Not compared before.** Leave out a study for which T-2702 already compared runs: [commands.csv](../seed-audit/commands.csv) has a row of its programs with a result other than `too slow`, `error`, `input missing` or `no seed set`.
7. **Safe to run.** Before any run the text of each program of a block, and of every repository program that it imports or names (followed to the end), is searched. A study is left out if one of them (a) imports a network library or calls `urlopen` or `urlretrieve`, (b) starts a program other than Python (`sys.executable`) or git, or starts one in a form that the search cannot read, (c) deletes files or folders (`rmtree`, `remove`, `unlink`, `rmdir`), (d) unpickles (`pickle`, `joblib.load`, `torch.load`, `read_pickle`, `allow_pickle=True`) or (e) names a home folder (`expanduser`, `Path.home`). The patterns are in `run.py`. This is a screen on text. The fence below is the barrier.
8. **Inputs.** We hold S01 (`DominicaCodas.csv` and `sperm-whale-dialogues.csv`), S02, the S03 table of Galápagos codas, S19A, S782M and the Watkins table, beside what is in the repository. A study whose commands stop for another input is counted as `input missing`. No text rule guesses this before the run.

## Order, time and fence

* The studies left after step 7 are sorted by name and shuffled with Python's `random.Random(20270102).shuffle`. They run in this order.
* Two studies at a time. A command that takes more than **60 s** is stopped (`too slow`). No new study is started after **4 hours** of wall time in stage 1. The rest are `not reached`. The order is random, so the part that was reached is a fair sample of the whole.
* [audit.py](../seed-audit/audit.py) and [seeded.py](../seed-audit/seeded.py) of T-2702 and the fenced running of fault-audit are imported unchanged. `run.py` only chooses the studies, their order and the budget.
* The whole runner is inside one `sandbox-exec` profile: no network, no writing outside the scratch folder, no reading of `~/.ssh`, `~/.aws`, `~/.config`, `~/.gnupg`, `~/.claude`, `~/Library/Keychains`, `~/Library/Application Support` or `~/Documents`, no keychain service, and only Python and git can be started. macOS does not allow a sandbox inside a sandbox, so `run.py` tells the imported module not to add its own, narrower, fence. It stops before the first program if a write outside or a connection succeeds.
* Python 3.13.3, numpy 2.6.0, scipy 1.18.1. No program of a study is edited in stages 1 and 2. Programs run in a copy of the repository outside the checkout.

## Stage 1: the sieve

Every command runs with its published seeds (`K = 0`) and with `K = 1` and `K = 2`. A study gets one of these states, by the first that applies to any of its commands that draw:

* `compared`: at least one command set a seed, ran with all three and could be compared.
* otherwise `input missing`, `error`, `too slow`, `stops under other seeds`, `other number of lines` or `no seed set`, as audit.py sorts them.

**Reproduction.** A file that the `K = 0` run writes and that has a committed file of the same name in the study folder is compared with it: the same numbers (to nine digits) and the same verdict words. A study with a file that differs is `not reproduced` and is not judged. A study with no such file is `unchecked`, and this is counted. For every study that is read, the deciding number at `K = 0` must also be the published one.

**Moved.** A compared study has `moved` if the sieve of T-2702 (`crossings` of audit.py) finds, between `K = 0` and another `K`, a changed verdict word, a p that crosses .05, .025 or .01, a number between 0 and .2 that crosses .05, or a moving p from .004 to .09. Otherwise it **holds by the sieve**. The sieve reads printed lines and written files only.

## Reading

The moved studies are read in the same random order, at most **40**. The others are listed as `moved, not read`. For each read study we take from its page and plan the word and the **deciding numbers**: a number that comes from random draws and is compared with a limit by the verdict rule. At most three per study, first those that could turn the word alone, then those nearest their limit in units of the window. Most moved numbers decide nothing. Then the study is `holds` and the reason is written down. `reading.csv` holds page, word, number, limit, draws, and what the current page already says (on its limit, withdrawn, qualified, or an earlier check with other seeds, by anyone). It is **committed before stage 2**. A page's later notes are read, and the repository is searched for seed checks of the study by others.

A study whose page gives no rule with a limit on a random number is marked `no draw in the rule`.

## Stages 2 and 3

* **Stage 2:** 24 more sets, `K = 3 to 26`, for a read study in which the word differs in stage 1, or a deciding number crosses its limit, or a deciding number that can turn the word lies within its window of the limit at `K = 0`. Windows:
  * a p from `N` shuffles against limit `L`: `3·sqrt(L(1−L)/N)`;
  * an end of a 95% interval from `B` draws against a limit: `2·w/sqrt(B)`, `w` the width of the interval at `K = 0`;
  * a count out of `n` random worlds or runs against limit `c`: `3·sqrt(n·q(1−q))`, `q = c/n`;
  * any other number from `B` draws against limit `L`: `3·|L|/sqrt(2B)`.
* **Stage 3:** at most 10 studies whose word differs in at least one of the 26 other sets get many more draws: every count of draws behind a deciding number is raised to at least 9,999, by changing that constant in a scratch copy. Published seeds, one run, limit 3,600 s.

## Classes and the answer

* **holds:** in every run the word is the published one and every deciding number is on its published side.
* **number on its limit:** a deciding number changes sides in some set, the word never does.
* **word hangs on the draw:** the word differs in at least one set. **On the wrong side** if more than half of the other sets differ.

**The answer** is how many of the compared studies have a word that hangs on the draw, and how many print another word with many draws. Compared means `compared` and not `not reproduced`. A compared study that did not move counts as holding, on three sets only. If more studies moved than were read, the read ones stand for the moved ones: the share is (hanging among read / read) times (moved / compared). The 95% interval is a percentile bootstrap that draws **authors** with replacement (10,000 draws, `random.Random(20270103)`), because one author holds many studies. We give the share with and without the author who has the most compared studies. "Verdicts of later studies hang on the random numbers" fails if no word changes in any set.

## Tone

We publish a list. No page or record of another author is changed. Studies are named by folder or track, and there is no table by author.

## What was seen before, and rivals

Exploratory: the same programs on the same recordings. Before this plan we had the results of T-2702, and of our #5784 for our own studies (6 of 42 words change). A quick scan gave rough sizes: about 3,600 study folders added since 24 December by others, about 1,590 that use random numbers, about 420 naming a checksum of a table we hold. No program of these studies was run by us for this question.

The strongest rival to a reassuring share: many words may be settled by a number that no draw can move, such as a sign or a count of dates, and many programs never run here (missing inputs, over 60 s). Both are counted. A second rival: the sieve misses a verdict that rests on an interval or a count whose printed word does not change.

## What it cannot show

A word that survives new seeds is not thereby right. Nothing here checks data, plans, clocks or code. Draws made by other means than `random` and `numpy.random` are not changed. Slow studies are not covered, and they may differ from fast ones. This says nothing new about whales.

## Note of 2 January 2027, before stage 1: other names of the inputs

After the study list was counted and three studies were run once to test the runner, and before stage 1. Commands name the same table in different ways. `INPUTS` therefore holds the tables under their own names and also as: `S19A.csv`, `RETAG.csv`, `retag.csv`, `retagged.csv` (S19A); `S02.csv`, `PacificCodas.csv` (S02); `DIALOGUES.csv`, `dialogues.csv` (the dialogues table); `med.csv`, `mediterranean_codas.csv`, `S782M.csv` (S782M). The name `S01.csv` is not given, because it is used for either S01 table. The three test runs (`target-clock-bouts`, `s02-5click-ici32-vs-dur`, `short-long-motifs`) are thrown away and repeated in stage 1.

## Note of 3 January 2027, after stage 1 and before any deciding number was read

* **Reproduction, as coded.** The rule was written in `tally.py` while stage 1 ran. A committed file counts as reached if any one command of the study reaches it. In JSON files the keys that both have are compared, without keys that name a time, date, path, version or checksum.
* **Missing libraries.** Only numpy and scipy are installed, and nothing may be downloaded. Studies that need pandas, sklearn, soundfile, openpyxl, xlrd or rdata are `error` or `input missing`.
* **Folder layout.** A command that expects an input under another folder layout or name than `INPUTS` has is `input missing`, also when we hold the table.

## Note of 3 January 2027, with the reading, before stage 2

Stage 1 had been seen for these studies, so the first two points are rules settled after results of `K = 1, 2` and before any other set. The result page says what the other reading would give.

* **A demand for the published seeded counts is no deciding number.** A condition that only asks a program to give its own published counts of a seeded simulation again (`shared-track`: 221 exclusions and 23 witnesses) fails under any other draw by construction. It is not read as a limit of the rule, and it is named.
* **Verdict not run.** If the command that produces the deciding numbers did not run here (over 60 s, or an input that we lack), the study is `verdict not run`, whatever its other commands did. It is not counted as compared.
* **No printed word.** Where a program prints no verdict word, the word is whether every listed number of the rule is met (`where` is `all` in `reading.csv`).
* **How the batch studies were read.** Many studies share one rule: supported if five cells have enough units, one sign and `p < .01`. For these a small script outside the repository took the cells from the `K = 0` result file and listed up to three p values, first those that can turn the word, then those nearest .01. Their rule and their page were checked by a search.
* **Earlier notes.** The theory pages of the read studies were searched for a withdrawal, a qualification or a check with other seeds.

## Note of 3 January 2027, after stage 2: a fault in the author rule, and the fix

The command of step 2 shows no adding commit for 1,029 new programs, because they arrived in a merge commit. `run.py` counted them as not ours. With merge commits included (`git log --reverse --no-renames --diff-merges=c`, the first commit that shows the path) every file has an author, our files are the same 148 as before, and none of them is in a study that was run. So the study list stands. The authors for the interval are taken by the corrected command.

## Note of 3 January 2027, before stage 3

Two studies print another word in some set.

* `echo-dependence` draws 64 seeds per half. Stage 3 draws 9,999 per half. With the published starts the two halves would then share seeds, so the repeat half starts at 111999 (after the first). The leave-one-out range, which is printed but not in the rule, is left out: it grows with the square of the seeds. Same fence, one process per half.
* `s01-113-cv-vs-duration` already draws 10,000, so there is nothing to raise.

## Note of 3 January 2027, after all results: what a review changed

A separate agent recounted the result from this plan. All points below were settled with every result known.

* **The interval.** `tally.py` had fixed the weight of a hanging study at 114/38 in every resample and every subset. The plan asks for (hanging / read) times (moved / compared), and this is now computed anew for each resample and subset. All studies: 0.0 to 5.4% in place of 0.0 to 4.5%. Without the largest author: 2.1% (0.0 to 6.9%) in place of 1.6% (0.0 to 5.2%). A resample without a read study counts as 0.
* **Verdict not run.** That rule was applied to the 40 read studies only. Some of the other 276 compared only a check or a calibration. The result page now also gives the share for the studies in which every listed program that sets a seed was compared. This rule is strict: it also drops studies whose verdict ran and whose side program did not.
* **Exact p.** The word of `s01-113-cv-vs-duration` depends on a sign-flip p over 11 units. These have only 2,048 sign patterns, so `exact.py` counts them all. The same is done for the two studies with a number on its limit (9 and 22 units).
* **The screen, as coded.** Lines that are only a comment are skipped, and only the steps of a block that are needed for a command that draws are searched. `dill`, `shelve` and `os.environ["HOME"]` are searched too.
