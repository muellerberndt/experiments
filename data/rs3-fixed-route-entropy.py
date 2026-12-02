"""Replay four material preparations and measure a receiver's joint classical record entropy.

Public RER revision 3318f625489d51c5a17bfb2be1b1d381b24f28f2, Python 3.11+, NumPy, SciPy, SymPy and a C++17 compiler.
python3 -B rs3-fixed-route-entropy.py --rer RER --verify RESULT.json
Without --verify the program prints a fresh JSON receipt.
By default this rebuilds the registered table in a temporary directory. Optionally supply --tables TABLES.bin to reuse a matching existing table.
All intervention settings use the existing native preparation runner; no readout uses hidden state.
"""

import argparse
from collections import Counter
from fractions import Fraction
from hashlib import sha256
from itertools import product
import json
from math import isclose, log
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import numpy as np


def entropy(histogram):
    total = sum(histogram.values())
    return -sum((count / total) * log(count / total) for count in histogram.values())


def replay(rer, tables):
    sys.path.insert(0, str(rer))
    from model.candidate_laws.reciprocal_seam.experiments.neutral_current.native_preparation import (
        NativePreparation,
        build_table,
    )
    from model.candidate_laws.reciprocal_seam.v3.particles.source_intervention import (
        journals,
    )
    from model.candidate_laws.reciprocal_seam.v3.engine import native_inputs

    candidate = rer / "model/candidate_laws/reciprocal_seam"
    runs = candidate / "v3/runs"
    # First two disjoint seams of the previously registered five-pair observer-13 instrument.
    declared = {1: [(0, 16), (1, 25)], 2: [(0, 64), (1, 12)]}
    dependencies = [
        "coupled/coupled_run.cpp",
        "coupled/make_tables.py",
        "experiments/neutral_current/native_preparation.py",
        "v3/engine.py",
        "v3/particles/source_intervention.py",
        "v3/runs/scheduled.cpp",
        "replay/pilot.json",
        "coupled/pilot-audit.json",
    ]
    hashes = {
        path: sha256((candidate / path).read_bytes()).hexdigest()
        for path in dependencies
    }
    seed, receiver = 2026120113, 13
    results = []
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        table = tables or build_table(root)
        hashes["calibration_table.bin"] = sha256(table.read_bytes()).hexdigest()
        executable = root / "scheduled"
        subprocess.run(
            ["c++", "-std=c++17", "-O3", runs / "scheduled.cpp", "-o", executable],
            check=True,
        )
        for level in (1, 2):
            work = root / str(level)
            work.mkdir()
            native = NativePreparation(work, table, level=level, seed=seed)
            baseline, commits = journals(native, native.untreated, executable, work)
            archive = runs / f"level{level}-seed{seed}.npz"
            hashes[str(archive.relative_to(candidate))] = sha256(
                archive.read_bytes()
            ).hexdigest()
            with np.load(archive, allow_pickle=False) as raw:
                assert np.array_equal(baseline, raw["first_receipts"])
                assert np.array_equal(native.untreated, raw["primary_rows"])
            eligible = set(map(int, np.flatnonzero(baseline[receiver] != 65535)))
            ports, _ = native_inputs(native.graph, native.reverse, native.untreated)
            seams = declared[level]
            assert all(
                a in eligible
                and b in eligible
                and b in dict(ports[a]).values()
                and a in dict(ports[b]).values()
                for a, b in seams
            )
            events = {}
            for bits in product((0, 1), repeat=2):
                loads = {
                    owner: value
                    for (a, b), bit in zip(seams, bits, strict=True)
                    for owner, value in ((a, 2 * bit), (b, 2 - 2 * bit))
                }
                input_draws = {i: (n, -1, -1, -1) for i, n in loads.items()}
                material = native.run(input_draws)
                recorded, actual = journals(native, material, executable, work)
                assert actual == commits
                assert np.array_equal(recorded == 65535, baseline == 65535)
                assert np.array_equal(recorded & 0xFFF3, baseline & 0xFFF3)
                received = {i: int((recorded[receiver, i] >> 2) & 3) for i in eligible}
                assert all(received[a] + received[b] == 2 for a, b in seams)
                decoded = tuple(received[a] for a, _ in seams)
                assert decoded == tuple(2 * b for b in bits)
                events[bits] = tuple(trit // 2 for trit in decoded)
            readings = []
            for p_same in (
                Fraction(1, 2),
                Fraction(5, 8),
                Fraction(3, 4),
                Fraction(7, 8),
            ):
                samples = Counter()
                for bits, read in events.items():
                    multiplicity = 8 * (p_same if bits[0] == bits[1] else 1 - p_same)
                    assert multiplicity.denominator == 1
                    samples[read] += int(multiplicity)
                assert sum(samples.values()) == 16
                ones = [
                    sum(n for word, n in samples.items() if word[b]) for b in (0, 1)
                ]
                assert ones == [8, 8]
                readings.append(
                    {
                        "probability_same_orientation": str(p_same),
                        "each_single_positive_out_of_16": ones,
                        "receiver_joint_counts_00_01_10_11": [
                            samples[b] for b in sorted(events)
                        ],
                        "joint_entropy_nats": entropy(samples),
                    }
                )
            results.append(
                {
                    "level": level,
                    "seed": seed,
                    "observer": receiver,
                    "seams": seams,
                    "receiver_origins": len(eligible),
                    "reachable_receiver_origin_entries_per_preparation": int(
                        np.sum(baseline != 65535)
                    ),
                    "baseline_first_receipts_array_sha256": sha256(
                        baseline.tobytes()
                    ).hexdigest(),
                    "productive_commits_each_preparation": commits,
                    "unchanged_origin_arrival_versions_and_ingress_slots": True,
                    "readings": readings,
                    "joint_entropy_derivative_per_unit_same_probability_at_3_over_4_nats": -log(
                        3
                    ),
                    "joint_entropy_derivative_at_fair_independent_preparation": 0.0,
                    "derivative_with_only_one_seam": 0.0,
                    "record_entropy_drop_from_fair_independent_to_three_quarters_same_nats": readings[
                        0
                    ]["joint_entropy_nats"]
                    - readings[2]["joint_entropy_nats"],
                }
            )
    return {
        "law": "Reciprocal Seam v3",
        "measurement": "Four fully replayed material preparations per level with observer 13 reading the orientations of two disjoint, mutually enrolled seams. Each seam always carries two loads. The preparer chooses probabilities over four measured words. Each portfolio totals 16 weighted records; these probabilities are controlled inputs. Both one-bit marginals are fair. Origin identity, arrival version, slot, reach and productive update count are checked on every observer.",
        "domain": "The entropy is the classical Shannon entropy of the two-bit receiver record over a declared preparation distribution. Arrival metadata alone does not determine an area response. No independently ranged proper area, proper volume, stress or regional vacuum is supplied.",
        "inputs_sha256": hashes,
        "full_spheres": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rer", type=Path, required=True)
    parser.add_argument("--tables", type=Path)
    parser.add_argument(
        "--verify",
        type=Path,
        help="Verify against a previously downloaded JSON receipt.",
    )
    args = parser.parse_args()
    result = replay(args.rer.resolve(), args.tables)
    if args.verify:
        # Normalize tuples to JSON arrays. Transcendental functions may differ in the last bit.
        expected = json.loads(args.verify.read_text())
        measured = json.loads(json.dumps(result))
        for a, b in zip(
            measured["full_spheres"], expected["full_spheres"], strict=True
        ):
            for key in (
                "joint_entropy_derivative_per_unit_same_probability_at_3_over_4_nats",
                "record_entropy_drop_from_fair_independent_to_three_quarters_same_nats",
            ):
                assert isclose(a[key], b[key], rel_tol=1e-12, abs_tol=1e-14)
                a[key] = b[key]
            for x, y in zip(a["readings"], b["readings"], strict=True):
                assert isclose(
                    x["joint_entropy_nats"], y["joint_entropy_nats"], rel_tol=1e-12
                )
                x["joint_entropy_nats"] = y["joint_entropy_nats"]
        if measured != expected:
            raise ValueError(
                "Source, preparations or records differ from the registered receipt"
            )
        print(
            "Verified all source hashes, sphere records, message distributions and entropy readings."
        )
    else:
        print(json.dumps(result, indent=2))
