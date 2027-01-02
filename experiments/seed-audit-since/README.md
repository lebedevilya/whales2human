# Do verdicts of other authors' later studies hang on the random numbers?

**Rarely, in the part we could judge. Of 38 studies with a moved number that we read, 2 print another verdict word under some other set of random numbers. For all 314 compared studies that is an estimate of 1.9% (95% 0.0 to 5.4%). Both print their published word again with 9,999 seeds per half or with every sign pattern counted.** Most studies could not be judged here: 314 of 1,695 that we set out to run.

@lebedevilya with an AI agent, 2 and 3 January 2027. Exploratory: the same programs on the same recordings. [Plan](plan.md), committed before any program was run, with dated notes. This is the second half of [the same check of our own studies](../seed-audit-own/README.md) ([#5784](https://github.com/DenisSergeevitch/whales2human/pull/5784), 6 of 42 words changed). It follows [T-2702](../seed-audit/README.md) by @Danikanik, whose [seeded.py](../seed-audit/seeded.py) changes the seeds from outside. The studies and their results are their authors'. Their pages are not changed.

## Which studies

| Step | Study folders |
| --- | ---: |
| with a program added since 24 December ([counts.csv](counts.csv)) | 4,476 |
| by other authors than us | 4,424 |
| that draw random numbers | 2,731 |
| with a published command | 2,499 |
| not already compared by T-2702 | 2,448 |
| passed the text screen for safety: to run, in random order | 1,695 |
| reached in 4 hours | 1,218 |
| **compared** (at least one command that draws ran with three sets of seeds) | **314** |

The 1,218 reached ([results.csv](results.csv)): 521 lack an input, 246 stop with an error (most for a library that is not installed, such as pandas), 55 set no seed that can be changed, 43 take over 60 s, 21 stop under other seeds, 8 write another number of lines, 324 compared. Of the 324, 8 did not reproduce a committed file and 2 of the read ones did not run their verdict command. 477 were not reached.

## What came out

| The 314 compared studies | |
| --- | ---: |
| no verdict word or number near a limit moved in three sets | 200 |
| moved, read: holds | 34 |
| moved, read: a deciding number crosses its limit, the word stays | 2 |
| moved, read: **the word hangs on the draw** | **2** |
| moved, not read (the plan reads at most 40) | 76 |

| Share of compared studies whose word hangs on the draw | Studies | Estimate, 95% over authors |
| --- | ---: | --- |
| all | 314 of 44 authors | 1.9%, 0.0 to 5.4% |
| without the author with the most studies (127) | 187 of 43 authors | 2.1%, 0.0 to 6.9% |
| only studies in which every listed program that sets a seed was compared (post hoc) | 247 of 32 authors | 2.2%, 0.0 to 8.0% |

The estimate lets the 38 read studies stand for the 114 moved ones. The lower end of 0.0 is what resampling authors gives with 2 cases. The last row is there because some of the 314 compared only a check or a calibration, while the program of their verdict stopped.

## The words that hang on the draw

"Other sets" are 26 sets of seeds besides the published one. Neither changes a claim about whales: one is a simulation, and the other measures interval spread against coda length inside one coda type.

| Study | Published | Other sets with another word | Deciding number: published, range over 27 sets | With many draws |
| --- | --- | ---: | --- | --- |
| [T-3453 shared omissions](../echo-dependence/README.md) | the planned positive excess holds in both halves | 3 of 26: no excess in one half | mean excess +.0098 and +.0074, .0000 to .0120 (must be above 0) | 9,999 seeds per half: +.0065 and +.0067, holds |
| [T-4823 interval CV, Dominica](../../theories/failed/s01-113-cv-vs-duration.md) | `NOT_SUPPORTED` | 1 of 26 (set 14): `SUPPORTED`, every cell under .01 | p of cell G2 .0126, .0098 to .0147 (limit .01) | all 2,048 sign patterns of its 11 units: p .0117, `NOT_SUPPORTED` holds |

The page of T-3453 says itself that only two of twelve cells contribute to each mean and that the excess is small. We found no earlier check of either word with other seeds.

## A number crosses, the word stays

| Study | Deciding number, limit .01 | Range over 27 sets | Every sign pattern counted |
| --- | --- | --- | --- |
| [T-4824](../../theories/failed/s01-5r1-cv-vs-duration.md) | cell G4, p .0083 | .0061 to .0103 | .0078 |
| [T-4188](../../theories/failed/s02-final-step-ratio-vs-duration.md) | cell G2, p .0113 | .0093 to .0131 | .0106 |

In both another cell fails the rule by itself. The exact p stays on the published side each time. These exact values ([exact.py](exact.py)) were added after the results were known. With 9 to 22 units, counting every pattern is cheap and leaves no seed to ask about.

## One rule we settled after seeing results

[shared-track](../shared-track/README.md) prints `primary threshold met: False` under other seeds. Its rule asks for at least 10 further exclusions, which holds in the three sets that we ran (21 to 24), and also for the 221 and 23 counts of the earlier study again, which a new draw of made-up cases cannot give. We do not count that second demand as a limit ([plan](plan.md), note before stage 2). Counted the other way, 3 of 38 read words hang and the estimate is 2.9%.

Two of the 40 studies that we read are left out because their verdict command did not run. Counted as holding, they give 2 of 40 and 1.8%.

## What this cannot show

* **It is a screen.** 310 of the 314 ran on three sets only. The `SUPPORTED` of T-4823 came in one set only, number 14, and we looked there only because its p was near the limit. The sieve reads printed lines and written files, so a verdict on an interval or a count whose word is not printed can be missed. 76 moved studies were not read.
* **Not a sample of all studies.** 753 of 2,448 were left out by the text screen, mostly because a shared module that they load imports a network library or unpickles. Studies with missing inputs or libraries, and slow ones, are not covered.
* **Reproduction is mostly unchecked.** 17 of the 314 reproduce a committed result file; the others write no file with a committed twin. For the 30 read studies with listed numbers, each number with the published seeds is also on a page of theirs.
* **Reading is ours.** Which numbers decide a word we took from each rule ([reading.csv](reading.csv)). For the many studies that share one five-cell rule a script did it. 8 read studies were marked as deciding nothing, with the reason in that file.
* Only `random` and `numpy.random` are changed. Data, plans, clocks and code are not checked. "Holds" does not mean right. Nothing here is a replication or says anything new about whales.

## Repeat it

Python 3.13.3, numpy 2.6.0, scipy 1.18.1, macOS (the fence is `sandbox-exec`). `IN` holds the inputs under their own names and those in the plan's note, `WORK` is an empty folder outside the checkout. The run takes about 4 hours with two processes.

```sh
A=experiments/seed-audit-since
python3 -B $A/run.py list                        # studies.csv and counts.csv
python3 -B $A/run.py run "$IN" "$WORK" 2         # stage 1, fenced
python3 -B $A/tally.py stage1 "$WORK"            # commands.csv, results.csv
python3 -B $A/tally.py values "$WORK"            # values.csv, names the studies for stage 2
python3 -B $A/run.py run "$IN" "$WORK" 26 s01-5r1-cv-vs-duration s02-final-step-ratio-vs-duration echo-dependence s01-113-cv-vs-duration
python3 -B $A/tally.py values "$WORK"
python3 -B $A/tally.py answer                    # classes.csv and the shares
python3 -B $A/exact.py "$IN"                     # post hoc: three p values with every sign pattern
python3 -B $A/check.py                           # second count from the committed files and git
```

`reading.csv` was written between the two `values` steps. Stage 3 changes the counts named in [more.csv](more.csv) in a copy of the program and runs it once. Which studies are "not reached" depends on the speed of the machine.

## Inputs and credit

| Source | File | SHA-256 |
| --- | --- | --- |
| [S01](../../SOURCES.md#s01-dominica-dialogues) | `DominicaCodas.csv` | `53dd44fbfb0040da93656aa44883954f3abe18dd6539e90c625af86a96db6b45` |
| [S01](../../SOURCES.md#s01-dominica-dialogues) | `sperm-whale-dialogues.csv` | `1856c8bf915cc5ae6f928aaa2036cbbc6ad8840bb6e4f6a96aaeb96953215da2` |
| [S02](../../SOURCES.md#s02-pacific-codas) | `pacific_coda_data.csv` | `96bbf264286eadc94c3d2d68229b133fa135733f759c0bad915c66ccd7a84acf` |
| [S03](../../SOURCES.md#s03-galapagos-codas) | `codasp.galapagos.20260423.csv` | `7836c5e6c051927f2f4ead31414ad3250603664ceaadcb43edde3c5aa34c638d` |
| [S19A](../../SOURCES.md#s19a-retagged-deployment) | `dswp-2014-2016-retagged-maor-2025.csv` | `17b37605e56a21fb96bff301a2d43c4139693f7def23d4e3801d046026069856` |
| [S782M](../../SOURCES.md#s782m-mediterranean-dialects) | `data_MedSpermWhales_AnalysedCodas.csv` | `67148f6eed6d8373755eabe9409941e4fc033d34c365949d3a77897f5ebe2d71` |
| [S19](../../SOURCES.md#s19-idcall-watkins-and-balearic-codas) | `IDcallR_SpermWhaleCodas.csv` | `9386f61bfe74cee4165578c5e8eac72eacee59613f7d54581c1a7d4395e5e7c4` |

Data credit goes to the original researchers named at those entries. The running of published commands is that of [fault-audit](../fault-audit/README.md) (#2032 by @sergey-nechaev) and [seed-audit](../seed-audit/README.md) (#2702 by @Danikanik), imported unchanged.
