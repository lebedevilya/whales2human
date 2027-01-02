"""Read the runs of run.py and the deciding numbers of reading.csv. The rules are in plan.md.

  python3 tally.py stage1 WORK          writes commands.csv and results.csv (one line per study that was run or to run)
  python3 tally.py show WORK STUDY ...  the moved lines of a study, for reading
  python3 tally.py values WORK          writes values.csv (word and deciding numbers of every run) and names the entries for stage 2
  python3 tally.py answer               classes.csv and the counts, from the committed csv files

Start it in the root of a checkout."""
import csv
import importlib.util
import json
import math
import operator
import random
import re
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
spec = importlib.util.spec_from_file_location("seed_audit", ROOT / "experiments/seed-audit/audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
base = audit.base
OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "==": operator.eq}
COMPARED = ("same", "no crossing", "word", "p", "number", "near")
MOVED = ("word", "p", "number", "near")
STATES = ("input missing", "error", "too slow", "stops", "length", "no seed set")
SKIPKEY = re.compile(r"(?i)sec|time_s|elapsed|date|version|path|file|sha|python|numpy|host")


def rows_of(name):
    p = HERE / name
    return list(csv.DictReader(p.open())) if p.exists() else []


def put(name, head, rows):
    with (HERE / name).open("w", newline="") as f:
        out = csv.DictWriter(f, head, lineterminator="\n", extrasaction="ignore")
        out.writeheader()
        out.writerows(rows)


def flat(x, at=""):
    if isinstance(x, dict):
        return {k: v for n, y in x.items() if not SKIPKEY.search(str(n)) for k, v in flat(y, f"{at}.{n}").items()}
    if isinstance(x, list):
        return {k: v for n, y in enumerate(x) for k, v in flat(y, f"{at}.{n}").items()}
    return {at: x}


def same_content(name, new, old):
    """The same numbers (to nine digits) and the same verdict words."""
    if name.endswith(".json"):
        try:
            a, b = flat(json.loads(new)), flat(json.loads(old))
        except ValueError:
            pass
        else:
            for k in a.keys() & b.keys():
                x, y = a[k], b[k]
                if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                    if not math.isclose(x, y, rel_tol=1e-8, abs_tol=1e-12) and not (x != x and y != y):
                        return False
                elif isinstance(x, str) and isinstance(y, str) and (x.isupper() or audit.WORD.fullmatch(x)) and x != y:
                    return False
            return bool(a.keys() & b.keys())
    sig = lambda t: [(audit.NUMBER.findall(u), [w.lower() for w in audit.WORD.findall(u)]) for u in base.lines(t)]
    return sig(new) == sig(old)


def reproduction(study, blocks, tracked):
    """yes: every committed file that a K = 0 run writes again is reached by one command; no: one is not; unchecked: none."""
    seen = {}
    for b in blocks:
        for s, r in zip(b["steps"], b["passes"].get("0", [])):
            if not s["id"] or r["code"] not in (0, 1, 2):
                continue
            for key, text in r["files"].items():
                mine = [key] if key in tracked else [f for f in tracked if f.startswith(f"experiments/{study}/") and Path(f).name == Path(key).name]
                if len(mine) == 1:
                    old = (ROOT / mine[0]).read_text(errors="replace")
                    seen[mine[0]] = seen.get(mine[0], False) or same_content(mine[0], text, old)
    return "unchecked" if not seen else "yes" if all(seen.values()) else "no"


def blocks_of(work, study):
    return [json.loads(f.read_text()) for f in sorted((work / "s" / study / "runs").glob("*.json"))]


def stage1(work):
    listed = [r for r in rows_of("studies.csv") if r["order"]]
    done = {line.split("\t")[0] for line in (work / "done-2.txt").read_text().splitlines()}
    tracked = set(subprocess.run(["git", "ls-files", "experiments"], capture_output=True, text=True, check=True).stdout.splitlines())
    commands, results = [], []
    for s in sorted(listed, key=lambda r: int(r["order"])):
        study = s["study"]
        row = dict(study=study, order=s["order"], state="not reached", moved="", reproduced="")
        if study in done:
            rows = audit.results(work / "s" / study)
            commands += [r | dict(study=study) for r in rows]
            kinds = {r["result"] for r in rows}
            row["state"] = "compared" if kinds & set(COMPARED) else next((k for k in STATES if k in kinds), "error")
            if row["state"] == "compared":
                row["moved"] = next((k for k in MOVED if k in kinds), "")
                row["reproduced"] = reproduction(study, blocks_of(work, study), tracked)
        results.append(row)
    put("commands.csv", ["study", "program", "arguments", "result", "seeds", "changed", "crossed", "page"], commands)
    put("results.csv", ["study", "order", "state", "moved", "reproduced"], results)
    print(len(results), "studies:", dict(Counter(r["state"] for r in results)))
    print("compared:", dict(Counter((r["moved"] or "not moved", r["reproduced"]) for r in results if r["state"] == "compared")))


def show(work, studies):
    for study in studies:
        pages = set()
        print(f"\n######## {study}")
        for r in audit.results(work / "s" / study):
            if r["result"] in MOVED:
                print("##", r["program"].split("/", 1)[1], r["arguments"][:80], "|", r["result"], f'{r["crossed"]}/{r["seeds"]}', "|", r["page"])
                seen = 0
                for k, found in enumerate(r["found"], 1):
                    for kind, u, v in found:
                        if kind != "length" and seen < 5:
                            seen += 1
                            print(f" K{k} {kind}: {u.strip()[:150]}  ->  {v.strip()[:150]}")


def step_of(blocks, program, args):
    for b in blocks:
        for n, s in enumerate(b["steps"]):
            if s["id"] and s["program"].endswith(program) and args in b["passes"]["0"][n]["args"]:
                yield b, n


def read(run, where):
    """"re:PATTERN" on the printed text, or "FILE::dotted.key" in a written JSON file whose name ends in FILE."""
    if where.startswith("re:"):
        found = re.search(where[3:], run["out"], re.S)
        return found[1] if found else None
    name, keys = where.split("::")
    texts = [t for k, t in run["files"].items() if k.endswith(name)]
    value = json.loads(texts[0] if texts else run["out"])
    for key in keys.split("."):
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def window(r, value):
    limit, draws = float(r["limit"]), float(r["draws"])
    if r["type"] == "p":
        return 3 * math.sqrt(limit * (1 - limit) / draws)
    if r["type"] == "ci":
        return 2 * float(r["width"]) / math.sqrt(draws)
    if r["type"] == "count":
        return 3 * math.sqrt(draws * (limit / draws) * (1 - limit / draws))
    return 3 * abs(limit) / math.sqrt(2 * draws)


def values(work):
    rows = []
    for r in rows_of("reading.csv"):
        if r["kind"] not in ("word", "number"):
            continue
        blocks = blocks_of(work, r["study"])
        found = list(step_of(blocks, r["program"], r["args"]))
        if not found:
            sys.exit(f"no command for {r['study']} {r['program']} {r['args']}")
        block, n = found[0]
        for k in sorted(block["passes"], key=int):
            run = block["passes"][k][n]
            if r["where"] == "all":  # a program that prints no word: the word is whether every number of the rule is met
                numbers = [x for x in rows_of("reading.csv") if x["study"] == r["study"] and x["kind"] == "number"]
                v = all(side(x, str(read(block["passes"][k][n], x["where"]))) for x in numbers)
            else:
                try:
                    v = read(run, r["where"])
                except (ValueError, KeyError, IndexError):
                    v = None
            rows.append(dict(study=r["study"], seeds=k, kind=r["kind"], name=r["name"], value="" if v is None else str(v)))
    put("values.csv", ["study", "seeds", "kind", "name", "value"], rows)
    for study, why in triggers(rows).items():
        print("stage 2:", study, "|", "; ".join(why))


def per_study(values_rows):
    """study: {K: (words, {name: value})}"""
    out = defaultdict(lambda: defaultdict(lambda: ({}, {})))
    for v in values_rows:
        out[v["study"]][int(v["seeds"])][0 if v["kind"] == "word" else 1][v["name"]] = v["value"]
    return out


def side(r, value):
    return None if value == "" else OPS[r["op"]](float(value), float(r["limit"]))


def triggers(values_rows):
    reading, out = rows_of("reading.csv"), {}
    for study, runs in per_study(values_rows).items():
        why, zero = [], runs[0]
        numbers = [r for r in reading if r["study"] == study and r["kind"] == "number"]
        for k in (1, 2):
            if k in runs and runs[k][0] != zero[0]:
                why.append("word differs")
            if k in runs and any(side(r, runs[k][1].get(r["name"], "")) != side(r, zero[1].get(r["name"], "")) for r in numbers):
                why.append("a number changes sides")
        for r in numbers:
            v = zero[1].get(r["name"], "")
            if r["turns"] == "yes" and v != "" and abs(float(v) - float(r["limit"])) <= window(r, v):
                why.append(f"within the window: {r['name']}")
        if why:
            out[study] = sorted(set(why))
    return out


def answer():
    reading, results = rows_of("reading.csv"), {r["study"]: r for r in rows_of("results.csv")}
    runs_of, more = per_study(rows_of("values.csv")), {r["study"]: r for r in rows_of("more.csv")}
    classes = []
    for study in sorted({r["study"] for r in reading}, key=lambda s: int(results[s]["order"])):
        mine = [r for r in reading if r["study"] == study]
        numbers = [r for r in mine if r["kind"] == "number"]
        kind = [r["kind"] for r in mine]
        row = dict(study=study, result="holds", other_sets=2, other_words=0, other_sides=0, many_draws=more.get(study, {}).get("outcome", ""))
        if "not reproduced" in kind:
            row["result"] = "not reproduced"
        elif "verdict not run" in kind:
            row["result"] = "verdict not run"
        elif "no draw" in kind:
            row["result"] = "no draw in the rule"
        elif "decides nothing" in kind:
            pass
        else:
            runs = runs_of[study]
            zero, others = runs[0], [runs[k] for k in sorted(runs) if k]
            words = sum(r[0] != zero[0] for r in others)
            sides = sum(any(side(n, r[1].get(n["name"], "")) != side(n, zero[1].get(n["name"], "")) for n in numbers) for r in others)
            row |= dict(other_sets=len(others), other_words=words, other_sides=sides)
            if words:
                row["result"] = "word on the wrong side" if 2 * words > len(others) else "word hangs on the draw"
            elif sides:
                row["result"] = "number on its limit"
        classes.append(row)
    put("classes.csv", ["study", "result", "other_sets", "other_words", "other_sides", "many_draws"], classes)
    shares(classes, results)


def shares(classes, results):
    """The share of compared studies whose word hangs on the draw, and its interval over authors."""
    new = set(subprocess.run(["git", "ls-tree", "-r", "--name-only", "1a41db49804f55dfccce705b48296a045ff55493", "experiments"], capture_output=True, text=True, check=True).stdout.splitlines())
    who = {}
    name = None
    # the oldest commit that shows the path, merge commits included (--diff-merges=c): some files arrive in a merge commit
    for line in subprocess.run(["git", "-c", "core.quotepath=off", "log", "1a41db49804f55dfccce705b48296a045ff55493", "--reverse", "--no-renames", "--diff-merges=c", "--format=@%an", "--name-only"], capture_output=True, text=True, check=True).stdout.splitlines():
        if line.startswith("@"):
            name = line[1:]
        elif line:
            who.setdefault(line, name)
    author = {}
    for f in sorted(new):
        if f.endswith(".py") and f in who and who[f] != "Ilya Lebedev":
            author.setdefault(f.split("/")[1], who[f])
    unjudged = {c["study"] for c in classes if c["result"] in ("not reproduced", "verdict not run")}
    compared = [s for s, r in results.items() if r["state"] == "compared" and r["reproduced"] != "no" and s not in unjudged]
    moved = [s for s in compared if results[s]["moved"]]
    read = {c["study"]: c for c in classes if c["study"] in moved}
    hang = [s for s, c in read.items() if c["result"].startswith("word")]
    weight = {s: len(moved) / len(read) if s in hang else 0.0 for s in compared} if read else {}
    print("compared:", len(compared), "moved:", len(moved), "read:", len(read), "word hangs:", len(hang))
    print("classes of read:", dict(Counter(c["result"] for c in classes)))
    top = Counter(author[s] for s in compared).most_common(1)[0]
    rng = random.Random(20270103)
    for label, keep in (("all", compared), ("without the largest author", [s for s in compared if author[s] != top[0]])):
        groups = defaultdict(list)
        for s in keep:
            groups[author[s]].append(weight.get(s, 0.0))
        g = list(groups.values())
        draws = []
        for _ in range(10000):
            pick = rng.choices(g, k=len(g))
            draws.append(sum(map(sum, pick)) / sum(map(len, pick)))
        draws.sort()
        share = sum(map(sum, g)) / len(keep)
        print(f"{label}: {len(keep)} studies of {len(g)} authors, share {share:.4f}, 95% {draws[249]:.4f} to {draws[9749]:.4f}, hanging {sum(s in hang for s in keep)}")
    print("largest author holds", top[1], "of", len(compared))


def main():
    what, rest = (sys.argv[1:2] or [""])[0], sys.argv[2:]
    if what == "stage1" and rest:
        stage1(Path(rest[0]).resolve())
    elif what == "show" and rest:
        show(Path(rest[0]).resolve(), rest[1:])
    elif what == "values" and rest:
        values(Path(rest[0]).resolve())
    elif what == "answer":
        answer()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
