"""Second count of the study list and of every reported number, written from plan.md. Imports none of run.py or tally.py.

  python3 check.py [FOLDER]      in the root of a checkout; FOLDER holds the csv files and README.md (default: beside this file)"""
import csv
import random
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(sys.argv[1]).resolve() if sys.argv[1:] else Path(__file__).resolve().parent
MAIN, BEFORE = "1a41db49804f55dfccce705b48296a045ff55493", "30b3fe95ea4aebfe6807cb1435a197a4b825eed7"
failed = []


def same(what, got, want):
    if got != want:
        failed.append(what)
        print("MISMATCH", what, "| recounted:", str(got)[:200], "| in the files:", str(want)[:200])


def table(name, folder=HERE):
    return list(csv.DictReader((folder / name).open()))


def git(*a):
    return subprocess.run(["git", "-c", "core.quotepath=off", *a], capture_output=True, text=True, check=True).stdout.splitlines()


# the population, steps 1 to 3 and 6, and the order
new = set(git("ls-tree", "-r", "--name-only", MAIN, "experiments")) - set(git("ls-tree", "-r", "--name-only", BEFORE, "experiments"))
who, name = {}, None
for line in git("log", MAIN, "--reverse", "--no-renames", "--diff-merges=c", "--format=@%an", "--name-only"):
    if line.startswith("@"):
        name = line[1:]
    elif line:
        who.setdefault(line, name)
programs = [f for f in new if f.endswith(".py")]
same("every new program has an author", sum(f not in who for f in programs), 0)
author = {}
for f in sorted(programs):
    if who.get(f) != "Ilya Lebedev":
        author.setdefault(f.split("/")[1], who.get(f))
counts = {r["step"]: int(r["studies"]) for r in table("counts.csv")}
same("folders with a new program", len({f.split("/")[1] for f in programs}), counts["study folders with a new program"])
same("of other authors", len(author), counts["of other authors"])
studies = table("studies.csv")
listed = [r["study"] for r in studies if r["order"]]
same("listed studies are new and by others", [r["study"] for r in studies if r["study"] not in author], [])
same("draw random numbers", len(studies), counts["draw random numbers"])
same("have a published command", sum(not r["left_out"].startswith("5") for r in studies), counts["have a published command"])
same("not compared by T-2702", sum(not r["left_out"].startswith(("5", "6")) for r in studies), counts["not compared by T-2702"])
same("passed the screen", len(listed), counts["passed the screen: to run"])
old = {r["program"].split("/")[1] for r in table("commands.csv", Path("experiments/seed-audit").resolve())
       if r["program"].startswith("experiments/") and r["result"] not in ("too slow", "error", "input missing", "no seed set")}
same("step 6", sorted(r["study"] for r in studies if r["left_out"].startswith("6")),
     sorted(r["study"] for r in studies if r["study"] in old and not r["left_out"].startswith("5")))
order = sorted(listed)
random.Random(20270102).shuffle(order)
same("random order", [r["study"] for r in sorted((r for r in studies if r["order"]), key=lambda r: int(r["order"]))], order)

# states and moves from the commands
kinds = defaultdict(set)
for r in table("commands.csv"):
    kinds[r["study"]].add(r["result"])
results = table("results.csv")
same("one result line per listed study, in order", [r["study"] for r in results], order)
for r in results:
    if r["state"] == "not reached":
        same("not reached has no command " + r["study"], kinds[r["study"]], set())
        continue
    k = kinds[r["study"]]
    state = "compared" if k & {"same", "no crossing", "word", "p", "number", "near"} else \
        next((x for x in ("input missing", "error", "too slow", "stops", "length", "no seed set") if x in k), "error")
    same("state " + r["study"], state, r["state"])
    if state == "compared":
        same("moved " + r["study"], next((x for x in ("word", "p", "number", "near") if x in k), ""), r["moved"])

# classes from reading.csv and values.csv
reading, values = table("reading.csv"), table("values.csv")
more = {r["study"]: r["outcome"] for r in table("more.csv")}
result = {r["study"]: r for r in results}
can_read = [r["study"] for r in results if r["state"] == "compared" and r["moved"] and r["reproduced"] != "no"]
same("the first 40 moved studies are read", list(dict.fromkeys(r["study"] for r in sorted(reading, key=lambda r: int(result[r["study"]]["order"])))), can_read[:40])
value = {(v["study"], int(v["seeds"]), v["kind"], v["name"]): v["value"] for v in values}
classes = {}
for study in can_read[:40]:
    mine = [r for r in reading if r["study"] == study]
    kind = {r["kind"] for r in mine}
    seeds = sorted({k for s, k, _, _ in value if s == study and k})
    words = sides = 0
    if "verdict not run" in kind:
        c = "verdict not run"
    elif "decides nothing" in kind:
        c = "holds"
    else:
        def word(k):
            return [value[study, k, "word", r["name"]] for r in mine if r["kind"] == "word"]

        def met(k):
            out = []
            for r in mine:
                if r["kind"] == "number":
                    v = value[study, k, "number", r["name"]]
                    limit = float(r["limit"])
                    out.append(v != "" and {"<": float(v or 0) < limit, "<=": float(v or 0) <= limit,
                                            ">": float(v or 0) > limit, ">=": float(v or 0) >= limit}[r["op"]])
            return out
        words = sum(word(k) != word(0) for k in seeds)
        sides = sum(met(k) != met(0) for k in seeds)
        c = ("word on the wrong side" if 2 * words > len(seeds) else "word hangs on the draw") if words else \
            "number on its limit" if sides else "holds"
    classes[study] = (c, words, sides)
written = {r["study"]: (r["result"], int(r["other_words"]), int(r["other_sides"])) for r in table("classes.csv")}
same("classes", classes, written)
same("many draws only for words that changed", sorted(more), sorted(s for s, c in classes.items() if c[0].startswith("word")))

# the shares and their intervals
compared = [r["study"] for r in results if r["state"] == "compared" and r["reproduced"] != "no" and classes.get(r["study"], ("",))[0] != "verdict not run"]
moved = [s for s in compared if result[s]["moved"]]
read = [s for s in moved if s in classes]
hang = [s for s in read if classes[s][0].startswith("word")]
top, most = Counter(author[s] for s in compared).most_common(1)[0]
ran, listed_programs = defaultdict(set), defaultdict(set)
for r in table("commands.csv"):
    if r["result"] in ("same", "no crossing", "word", "p", "number", "near"):
        ran[r["study"]].add(r["program"])
    if r["result"] != "no seed set":
        listed_programs[r["study"]].add(r["program"])
shares = []
for keep in (compared, [s for s in compared if author[s] != top], [s for s in compared if not listed_programs[s] - ran[s]]):
    people = list(dict.fromkeys(author[s] for s in keep))
    has = {a: [s for s in keep if author[s] == a] for a in people}
    size = {a: (len(has[a]), len(set(has[a]) & set(moved)), len(set(has[a]) & set(read)), len(set(has[a]) & set(hang))) for a in people}

    def estimate(chosen):  # plan: (hanging among read / read) times (moved / compared)
        total = [sum(size[a][i] for a in chosen) for i in range(4)]
        return total[3] / total[2] * total[1] / total[0] if total[2] else 0.0

    rng = random.Random(20270103)
    draws = sorted(estimate(rng.choices(people, k=len(people))) for _ in range(10000))
    shares.append((len(keep), len(people), estimate(people), draws[249], draws[9749]))

# the page says these numbers
page = (HERE / "README.md").read_text()
state = Counter(r["state"] for r in results)
n = Counter(c[0] for c in classes.values())
for text in [f"Of {len(read)} studies with a moved number that we read, {len(hang)} print",
             f"all {len(compared)} compared studies that is an estimate of {shares[0][2]:.1%} (95% {100 * shares[0][3]:.1f} to {shares[0][4]:.1%})",
             f"| reached in 4 hours | {len(results) - state['not reached']:,} |",
             f"{state['input missing']} lack an input, {state['error']} stop with an error",
             f"{state['no seed set']} set no seed that can be changed, {state['too slow']} take over 60 s, {state['stops']} stop under other seeds, {state['length']} write another number of lines, {state['compared']} compared",
             f"| no verdict word or number near a limit moved in three sets | {len(compared) - len(moved)} |",
             f"| moved, read: holds | {n['holds']} |",
             f"| moved, read: a deciding number crosses its limit, the word stays | {n['number on its limit']} |",
             f"| moved, read: **the word hangs on the draw** | **{len(hang)}** |",
             f"| moved, not read (the plan reads at most 40) | {len(moved) - len(read)} |",
             f"| all | {shares[0][0]} of {shares[0][1]} authors | {shares[0][2]:.1%}, {100 * shares[0][3]:.1f} to {shares[0][4]:.1%} |",
             f"| without the author with the most studies ({most}) | {shares[1][0]} of {shares[1][1]} authors | {shares[1][2]:.1%}, {100 * shares[1][3]:.1f} to {shares[1][4]:.1%} |",
             f"(post hoc) | {shares[2][0]} of {shares[2][1]} authors | {shares[2][2]:.1%}, {100 * shares[2][3]:.1f} to {shares[2][4]:.1%} |",
             f"{len(compared) - sum(len({k for s, k, _, _ in value if s == x}) > 3 for x in classes)} of the {len(compared)} ran on three sets only",
             f"{counts['passed the screen: to run']:,} |", f"{counts['not compared by T-2702']:,} |"]:
    same("README: " + text, text in page, True)
sys.exit(f"{len(failed)} mismatches" if failed else print(
    f"check passed: {len(studies)} studies listed, {len(compared)} compared, {len(read)} read, {len(hang)} words hang, shares {shares[0][2]:.4f} and {shares[1][2]:.4f}"))
