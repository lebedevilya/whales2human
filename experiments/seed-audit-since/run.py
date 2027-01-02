"""Seed check of other authors' studies added since 24 December 2026. The rules are in plan.md.

  python3 run.py list                                   count and screen the studies, write studies.csv
  python3 run.py run INPUTS WORK [SEEDS [STUDY ...]]    fenced: run in the order of studies.csv, SEEDS other seed sets (2)

Start it in the root of a checkout. INPUTS holds the inputs under the names that the commands use, WORK is a folder outside the
checkout. Without STUDY it runs stage 1 and starts no new study after AUDIT_HOURS (4). AUDIT_LIMIT is the time for one command (60 s).
The running is that of ../seed-audit/audit.py (#2702) and ../fault-audit/audit.py (#2032), imported unchanged. macOS only."""
import csv
import importlib.util
import json
import os
import queue
import random
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import types
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = Path.cwd()
MAIN, BEFORE, SEED = "1a41db49804f55dfccce705b48296a045ff55493", "30b3fe95ea4aebfe6807cb1435a197a4b825eed7", 20270102
OURS = "Ilya Lebedev"
os.environ.setdefault("AUDIT_LIMIT", "60")
spec = importlib.util.spec_from_file_location("seed_audit", ROOT / "experiments/seed-audit/audit.py")
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
base = audit.base
UNSAFE = [
    ("network", r"^\s*(?:from|import)\s+(?:[\w.]+,\s*)*(urllib\.request|urllib3|requests|httpx|aiohttp|socket|ftplib|smtplib|http\.client|webbrowser|paramiko|huggingface_hub|datasets|gdown|wget)\b|urlopen|urlretrieve|from urllib import .*request"),
    ("other program", r"os\.(system|popen|exec\w*|spawn\w*|posix_spawn)\b|\bpty\.|from subprocess import|subprocess\.(run|Popen|call|check_call|check_output|getoutput|getstatusoutput)\b(?!\(\s*\[\s*(sys\.executable|[\"']git[\"']))"),
    ("deletes", r"\brmtree\b|\bos\.(remove|unlink|rmdir)\b|\.(unlink|rmdir)\("),
    ("unpickles", r"\bc?[pP]ickle\.loads?\b|joblib\.load|torch\.load|read_pickle|allow_pickle\s*=\s*True|\bdill\.load|\bshelve\."),
    ("home folder", r"expanduser|Path\.home\(|os\.environ(\.get\(|\[)\s*[\"']HOME"),
]


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout


def study_of(path):
    return path.split("/")[1]


def authors():
    """path: git author of the oldest commit that added it."""
    out, who = {}, None
    for line in git("-c", "core.quotepath=off", "log", MAIN, "--reverse", "--no-renames", "--diff-filter=A", "--format=@%an", "--name-only", "--", "experiments").splitlines():
        if line.startswith("@"):
            who = line[1:]
        elif line:
            out.setdefault(line, who)
    return out


def closure(programs):
    """program: the repository programs that it imports or names, followed to the end."""
    text = {f: Path(f).read_text(errors="replace") for f in programs}
    near = defaultdict(list)
    for f in text:
        near[Path(f).name].append(f)

    def uses(f):
        s = text[f]
        names = {n.split(".")[-1] + ".py" for m in re.finditer(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w., ]+))", s, re.M) for n in re.split(r"[, ]+", m[1] or m[2])}
        names |= {Path(n).name for n in re.findall(r"[\"']([\w./-]+\.py)[\"']", s)}
        return {g for n in names for g in near.get(n, []) if len(near[n]) == 1 or Path(g).parent == Path(f).parent or Path(g).parent.name in s}

    def all_of(f):
        seen, todo = {f}, [f]
        while todo:
            for g in uses(todo.pop()) - seen:
                seen.add(g)
                todo.append(g)
        return seen
    return all_of, text


def needed(all_steps):
    """The steps that audit.run_block runs: those with a number and those whose output they read."""
    todo = []
    for s in reversed(all_steps):
        if s["id"] or any(base.tail(s) & base.tail(t) for t in todo if t["id"]) or any(t["stdin"] == "|" for t in todo[-1:]):
            todo.append(s)
    return todo[::-1]


def skipped(s):
    return bool(audit.SKIP.search(" ".join([s["program"], *s["given"]])))


def population():
    """The steps 1 to 7 of the plan. Returns the counts, {study: why left out or ""}, the order and {study: [(page, line, steps)]}."""
    new = set(git("ls-tree", "-r", "--name-only", MAIN, "experiments").split("\n")) - set(git("ls-tree", "-r", "--name-only", BEFORE, "experiments").split("\n"))
    who = authors()
    mine = {f for f in new if f.endswith(".py") and who.get(f) != OURS}
    every = {study_of(f) for f in new if f.endswith(".py")}
    counts = [("study folders with a new program", len(every)), ("of other authors", len({study_of(f) for f in mine}))]
    drawn, programs = audit.drawing()
    chosen = {f for f in mine if f in drawn}
    why = {study_of(f): "" for f in chosen}
    counts.append(("draw random numbers", len(why)))
    found, _ = base.blocks(chosen, programs)
    blocks = defaultdict(list)
    for page, line, all_steps in found:
        for study in sorted({study_of(s["program"]) for s in all_steps if s["id"] and not skipped(s)}):
            blocks[study].append((page, line, [s | dict(id=s["id"] if s["id"] and study_of(s["program"]) == study and not skipped(s) else None) for s in all_steps]))
    for study in why:
        if study not in blocks:
            why[study] = "5: no published command"
    old = {study_of(r["program"]) for r in csv.DictReader((ROOT / "experiments/seed-audit/commands.csv").open())
           if r["program"].startswith("experiments/") and r["result"] not in ("too slow", "error", "input missing", "no seed set")}
    for study in why:
        if not why[study] and study in old:
            why[study] = "6: compared by T-2702"
    counts.append(("have a published command", sum(w != "5: no published command" for w in why.values())))
    counts.append(("not compared by T-2702", sum(not w for w in why.values())))
    all_of, text = closure(programs)
    flags = {}

    def unsafe(f):
        if f not in flags:
            body = "\n".join(x for x in text[f].splitlines() if not x.lstrip().startswith("#"))
            flags[f] = [name for name, pat in UNSAFE if re.search(pat, body, re.M)]
        return flags[f]
    for study in why:
        if not why[study]:
            found = sorted({n for _, _, all_steps in blocks[study] for s in needed(all_steps) for f in all_of(s["program"]) for n in unsafe(f)})
            if found:
                why[study] = "7: " + ", ".join(found)
    order = sorted(s for s in why if not why[s])
    random.Random(SEED).shuffle(order)
    counts.append(("passed the screen: to run", len(order)))
    return counts, why, order, blocks


def fence(work):
    real = lambda p: os.path.realpath(p)
    home = real(Path.home())
    closed = " ".join(f'(subpath "{home}/{x}")' for x in (".ssh", ".aws", ".config", ".gnupg", ".claude", "Library/Keychains", "Library/Application Support", "Documents"))
    closed += "".join(f' (literal "{home}/{x}")' for x in (".netrc", ".git-credentials"))
    tools = " ".join(f'(subpath "{p}")' for p in (real(sys.base_prefix), real(sys.prefix), sys.prefix, "/Library/Developer/CommandLineTools"))
    return ('(version 1)(allow default)(deny network*)(deny file-write*)'
            f'(allow file-write* (subpath "{real(work)}") (subpath "/dev"))(deny file-read* {closed})'
            '(deny mach-lookup (global-name "com.apple.SecurityServer") (global-name "com.apple.securityd.xpc") (global-name "com.apple.secd"))'
            f'(deny process-exec*)(allow process-exec* (literal "/usr/bin/git") {tools})')


def check_fence(work):
    """Both must fail, or nothing is run."""
    for what, try_it in (("a write outside WORK", lambda: (work.parent / "fence-probe").write_text("x")),
                         ("a connection", lambda: socket.create_connection(("1.1.1.1", 443), timeout=5))):
        try:
            try_it()
        except PermissionError:
            continue
        sys.exit(f"the fence does not hold: {what} did not fail with a refusal")
    print("fence holds: no write outside WORK, no network", flush=True)


def stage(work, root, seeds, studies, blocks, hours):
    base.HERE, base.sys = work, types.SimpleNamespace(platform="fenced outside", executable=sys.executable)
    shutil.copy(ROOT / "experiments/seed-audit/seeded.py", work / "mended.py")
    names = {}
    for f in sorted(root.rglob("*"), key=lambda p: (len(p.parts), p)):
        names.setdefault(f.name, f)
    if not (work / "repo").exists():
        (work / "part").mkdir()
        tar = subprocess.Popen(["git", "archive", "HEAD"], stdout=subprocess.PIPE)
        import tarfile
        with tarfile.open(fileobj=tar.stdout, mode="r|") as t:
            t.extractall(work / "part", filter="data")
        if tar.wait():
            sys.exit("git archive HEAD failed")
        (work / "part").rename(work / "repo")
    todo = queue.Queue()
    for s in studies:
        todo.put(s)
    start = time.time()

    def worker(i):
        w = work / f"w{i}"
        if not (w / "repo").exists():
            shutil.copytree(work / "repo", w / "repo", symlinks=True)
        (w / "home").mkdir(parents=True, exist_ok=True)
        while not (hours and time.time() - start > hours * 3600):
            try:
                study = todo.get_nowait()
            except queue.Empty:
                return
            out = work / "s" / study / "runs"
            out.mkdir(parents=True, exist_ok=True)
            began = time.time()
            for n, (page, line, all_steps) in enumerate(blocks[study]):
                f = out / f"{n:04d}.json"
                old = json.loads(f.read_text()) if f.exists() else dict(passes={}, seeds=-1)
                if old["seeds"] >= seeds:
                    continue
                try:
                    done = audit.run_block(w, root, names, all_steps, seeds, old["passes"])
                except Exception as e:                             # one odd block must not stop the others
                    done = dict(steps=[], passes={"0": []}, failed=repr(e)[:200])
                f.write_text(json.dumps(dict(page=page, line=line, seeds=seeds, **done)))
            print(f"{study} {time.time() - began:.0f} s", flush=True)
            with (work / f"done-{seeds}.txt").open("a") as f:
                f.write(f"{study}\t{time.time() - start:.0f}\n")

    threads = [threading.Thread(target=worker, args=(i,)) for i in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("stage ended after", round(time.time() - start), "s,", todo.qsize(), "studies not started", flush=True)


def main():
    what, rest = (sys.argv[1:2] or [""])[0], sys.argv[2:]
    if what == "list":
        counts, why, order, _ = population()
        with (HERE / "studies.csv").open("w", newline="") as f:
            out = csv.writer(f, lineterminator="\n")
            out.writerow(["study", "order", "left_out"])
            out.writerows([s, order.index(s) + 1, ""] for s in order)
            out.writerows([s, "", why[s]] for s in sorted(why) if why[s])
        with (HERE / "counts.csv").open("w", newline="") as f:
            csv.writer(f, lineterminator="\n").writerows([("step", "studies"), *counts])
        for step, n in counts:
            print(f"{n:6d}  {step}")
    elif what == "run" and len(rest) >= 2:
        root, work = Path(os.path.abspath(rest[0])), Path(os.path.realpath(rest[1]))
        if not os.environ.get("AUDIT_FENCED"):
            for d in ("home", "tmp"):
                (work / d).mkdir(parents=True, exist_ok=True)
            env = dict(PATH="/usr/bin:/bin", HOME=str(work / "home"), TMPDIR=str(work / "tmp"), AUDIT_FENCED="1", LANG="en_US.UTF-8",
                       GIT_CONFIG_GLOBAL="/dev/null", AUDIT_LIMIT=os.environ["AUDIT_LIMIT"], AUDIT_HOURS=os.environ.get("AUDIT_HOURS", "4"),
                       PYTHONDONTWRITEBYTECODE="1")
            os.execve("/usr/bin/sandbox-exec", ["sandbox-exec", "-p", fence(work), sys.executable, "-B", *sys.argv], env)
        check_fence(work)
        _, _, order, blocks = population()
        seeds = int(rest[2]) if len(rest) > 2 else 2
        stage(work, root, seeds, rest[3:] or order, blocks, 0 if rest[3:] else float(os.environ["AUDIT_HOURS"]))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
