#!/usr/bin/env python3
"""Read-only admission check for extending the frozen WP5h production replay."""
import argparse
import csv
import hashlib
import importlib.util
import json
import platform
import sys
import time
sys.dont_write_bytecode = True
from pathlib import Path

import numpy as np
import scipy

BASE = Path("first_science/b1/planb_validation")
ROOTS = list(range(2026120300, 2026120310))
R = 20
SOURCE_BLOBS = {
    "wp5f_range_prior_v1/replay.py": "29aceae5e1949ae0b8029d1a166e0a4db5286034",
    "wp5h_precision_v1/replay.py": "7b4a3ee6f9325fd12e18a17374caa9c5cb1a1df4",
}
POLICIES = ("random", "balanced", "kg_one_step", "kg_two_stage_adaptive", "kg_two_stage_uniform")
BASES = [(p, "additive") for p in POLICIES] + [(p, "exchangeable") for p in POLICIES[2:4]]
CASES = [(p, k, s) for p in ("baseline", "generic") for k, s in BASES]
CASES += [("baseline", k, s) for k in POLICIES[2:4] for s in ("independent", "cell_specific")]
SUMMARY_FILES = {"aggregate.csv", "curves.csv", "block_means.csv", "contrasts.csv", "block_contrasts.csv", "audit.csv"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def blob(path):
    raw = Path(path).read_bytes()
    return hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()


def readj(path):
    return json.loads(Path(path).read_text())


def rows(path):
    with Path(path).open(newline="") as f:
        return list(csv.DictReader(f))


def hashed_file(path, expected):
    require(path.is_file(), f"Missing file: {path}")
    require(sha(path) == expected, f"SHA-256 mismatch: {path}")


def audit_npz(path, Y, budgets, tol, expected_audit=True):
    m, c = Y.shape
    with np.load(path, allow_pickle=False) as z:
        pp, rec, regret, pcs = (z[k] for k in ("paths", "recommendations", "regret", "pcs"))
        require(pp.shape == (c * R, budgets[-1]), f"Path shape: {path}")
        require(all(a.shape == (c * R, len(budgets)) for a in (rec, regret, pcs)), f"Terminal shape: {path}")
        require(np.issubdtype(pp.dtype, np.integer) and np.issubdtype(rec.dtype, np.integer), f"Index dtype: {path}")
        require((pp >= 0).all() and (pp < m*c).all(), f"Path bounds: {path}")
        require((rec >= 0).all() and (rec < m).all(), f"Recommendation bounds: {path}")
        require(np.array_equal(pp[:, :m], np.repeat(np.arange(c), R)[:, None] + c*np.arange(m)), f"Charged common start: {path}")
        require((np.diff(np.sort(pp, axis=1), axis=1) > 0).all(), f"Repeated acquisition: {path}")
        truth = Y.mean(axis=1)
        expected = np.maximum(0, truth[rec] - truth.min())
        require(np.array_equal(regret, expected), f"Regret mismatch: {path}")
        require(np.array_equal(pcs, expected <= tol), f"PCS mismatch: {path}")
        if expected_audit:
            a = z["audit"]
            require(a.shape == (3,) and np.isfinite(a).all() and (a >= 0).all() and a.max() < 1e-10, f"Stored audit metrics: {path}")
        return regret.copy(), pcs.copy(), len(pp), regret.size


def near(x, y, label):
    require(np.isclose(float(x), float(y), rtol=0, atol=1e-12), f"Summary mismatch: {label}: {x} != {y}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    home = Path.home() / "praise"
    parser.add_argument("--repo", type=Path, default=home / "praise-cao-sim")
    parser.add_argument("--wp5h", type=Path, default=home / "wp5h_precision_v1")
    parser.add_argument("--wp5f", type=Path, default=home / "wp5f_range_prior_v1")
    parser.add_argument("--historical", type=Path, default=home / "planb_b1_fixed_budget_v1/seven_method_matrix.csv")
    parser.add_argument("--fresh", type=Path, help="Defaults to original matrix in repository")
    parser.add_argument("--cmms", type=Path, default=home / "wp3a_cmms_2026_11_27_v1/reference/primary.csv")
    args = parser.parse_args()
    start = time.perf_counter()
    repo = args.repo.resolve() / BASE
    fresh = args.fresh or repo / "results/b0001_original_policies_v1/01_baseline/seven_method_matrix.csv"
    for rel, expected in SOURCE_BLOBS.items():
        path = repo / rel
        require(path.is_file(), f"Missing pinned engine: {path}")
        require(blob(path) == expected, f"Git blob differs from frozen engine: {path}")
    spec = importlib.util.spec_from_file_location("cv200_verified_wp5f", repo / "wp5f_range_prior_v1/replay.py")
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    data = {n: old.load(n, p) for n, p in (("historical", args.historical), ("fresh", fresh), ("cmms", args.cmms))}
    print("PINNED ENGINES AND THREE REFERENCE MATRICES PASS", flush=True)
    for name, d in data.items():
        print(f"  {name}: {d[1].shape}, {d[7]}", flush=True)

    h = args.wp5h
    f = args.wp5f
    manifest = readj(h / "manifest.json")
    plan = readj(h / "plan.json")
    require(manifest["plan"] == plan, "WP5h embedded plan differs from plan.json")
    require(plan["roots"] == ROOTS and plan["reps_per_block"] == R, "Unexpected WP5h seed blocks")
    require(plan["cases"] == [list(c) for c in CASES], "Unexpected WP5h case design")
    require(manifest["trajectories"] == 158400 and manifest["terminals"] == 2059200, "Incorrect WP5h manifest totals")
    for field, p in (
        ("script_sha256", repo/"wp5h_precision_v1/replay.py"),
        ("protocol_sha256", repo/"wp5h_precision_v1/PROTOCOL.md"),
        ("engine_sha256", repo/"wp5f_range_prior_v1/replay.py"),
        ("wp5f_manifest_sha256", f/"manifest.json"),
    ):
        hashed_file(p, plan[field])
    m5 = readj(f/"manifest.json")
    require(m5["root"] == 20261203 and m5["repeats"] == R, "Unexpected WP5f regression source design")
    hashed_file(repo/"wp5f_range_prior_v1/replay.py", m5["script_sha256"])
    refs5 = {r["name"]: r for r in m5["references"]}
    refs = {r["name"]: r for r in plan["refs"]}
    require(set(refs) == set(refs5) == set(data), "Reference names differ")
    for name, d in data.items():
        require(refs[name] == refs5[name], f"Reference manifest mismatch: {name}")
        require(refs[name]["source_sha256"] == d[7] and not refs[name]["reconstructed"], f"Reference hash/reconstruction: {name}")
        require(refs[name]["budgets"] == list(d[4]) and refs[name]["shape"] == list(d[1].shape) and refs[name]["methods"] == list(d[6]), f"Reference geometry: {name}")
    for name, d in data.items():
        for policy in POLICIES[2:4]:
            for structure in ("additive", "exchangeable"):
                fn = "_".join((name, "baseline", policy, structure)) + ".npz"
                p = f / fn
                hashed_file(p, m5["results_sha256"][fn])
                audit_npz(p, d[1], d[4], old.TOL, expected_audit=False)
    print("WP5f REGRESSION INPUTS PASS: 12 archived configurations (not rerun)", flush=True)

    require(set(manifest["summary_hashes"]) == SUMMARY_FILES, "WP5h summary names differ")
    for name, digest in manifest["summary_hashes"].items():
        hashed_file(h/name, digest)
    expected_keys = [(ref, *case) for ref in data for case in CASES]
    filenames = {"_".join(k)+".npz": k for k in expected_keys}
    require(set(manifest["block_hashes"]) == {f"block{i:02d}" for i in range(10)}, "Wrong manifest block set")
    # Keep only budget-wise sums, not full raw histories, across blocks.
    sums = {k: [np.zeros(13), np.zeros(13), 0] for k in expected_keys}
    nt = nd = nf = 0
    for i in range(10):
        label = f"block{i:02d}"
        folder = h / label
        complete = readj(folder / "complete.json")
        require(complete == manifest["block_hashes"][label], f"Block manifest mismatch: {label}")
        require(set(complete) == set(filenames) == {p.name for p in folder.glob("*.npz")}, f"Block file set mismatch: {label}")
        for fn, key in filenames.items():
            p = folder/fn
            hashed_file(p, complete[fn])
            d = data[key[0]]
            r, pcs, t, decisions = audit_npz(p, d[1], d[4], old.TOL)
            sums[key][0] += r.sum(axis=0)
            sums[key][1] += pcs.sum(axis=0)
            sums[key][2] += t
            nt += t
            nd += decisions
            nf += 1
        print(f"  {label} PASS: 54 verified files", flush=True)
    require((nf, nt, nd) == (540, 158400, 2059200), "Verified WP5h raw totals differ")
    keys = ("reference", "prior", "policy", "structure")
    def key(row):
        return tuple(row[k] for k in keys)
    ag = rows(h/"aggregate.csv")
    require(len(ag) == len(expected_keys) and {key(r) for r in ag} == set(expected_keys), "Aggregate keys differ")
    for row in ag:
        reg, pcs, n = sums[key(row)]
        near(reg.mean()/n, row["mean_regret"], key(row))
        near(pcs.mean()/n, row["mean_pcs"], key(row))
    curves = rows(h/"curves.csv")
    expected = {(k,b) for k in expected_keys for b in data[k[0]][4]}
    require(len(curves) == 702 and {(key(row),int(row["budget"])) for row in curves} == expected, "Curve keys differ")
    for row in curves:
        k = key(row)
        reg, pcs, n = sums[k]
        j = data[k[0]][4].index(int(row["budget"]))
        near(reg[j]/n, row["mean_regret"], (k,j))
        near(pcs[j]/n, row["pcs"], (k,j))
    # Verify text-normalized frozen summaries against the committed evidence.
    for name in ("aggregate", "contrasts", "audit"):
        frozen = repo / "wp5h_precision_v1" / f"frozen_{name}.csv"
        actual, archived = rows(h/f"{name}.csv"), rows(frozen)
        require(len(actual) == len(archived), f"Frozen {name} row count differs")
        for a,b in zip(actual,archived):
            require(a.keys()==b.keys(), f"Frozen {name} columns differ")
            for k in a:
                if a[k] == b[k]:
                    continue
                try:
                    near(a[k], b[k], (name,k))
                except (ValueError,TypeError):
                    raise ValueError(f"Frozen {name} differs: {k}: {a[k]} != {b[k]}")
    print("RAW AGGREGATES AND 702 BUDGET CURVE ROWS PASS", flush=True)
    print("CV200_PREFLIGHT_PASS", flush=True)
    print(json.dumps({"wp5h_manifest_sha256":sha(h/"manifest.json"),
                      "wp5h_plan_sha256":sha(h/"plan.json"),"files":nf,"trajectories":nt,"terminal_decisions":nd,
                      "environment":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__},
                      "production_versions":plan["versions"],"elapsed_seconds":round(time.perf_counter()-start,2)},indent=2))
    print("No files written; no simulations or acquisition paths rerun.", flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print(f"CV200_PREFLIGHT_FAIL: {type(exc).__name__}: {exc}", file=sys.stderr, flush=True)
        sys.exit(1)
