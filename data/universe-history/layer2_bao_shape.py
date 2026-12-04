"""Ruler-free projection of the Atlas BAO comparison, not a native survey."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
INPUT_HASH = "526a9ce71762d0d258c2ba382b8da217693678aaee59290b33fed788bbfae49c"
BASELINES = ("OPH_conditional", "Planck_flat_LCDM")
SURVEYS = ("DESI_DR2_BAO", "DESI_DR2_galaxies_plus_Lyman_alpha_full_shape")


def project(data, name):
    survey = data[name]
    indices = {(z, q): i for i, (z, q) in enumerate(zip(data["redshifts"], data["quantity"], strict=True))}
    pairs = [(z, i, indices[(z, "DH_over_rs")]) for (z, q), i in indices.items()
             if q == "DM_over_rs" and (z, "DH_over_rs") in indices]
    assert len(pairs) == 6 and len({i for _, m, h in pairs for i in (m, h)}) == 12
    m, h = np.array([(m, h) for _, m, h in pairs]).T
    measured = np.asarray(survey["measured_ratios"])
    covariance = np.asarray(survey["covariance"])
    both = np.array([survey["fixed_cases"][k]["predicted_ratios"] for k in BASELINES])
    ratios = both[:, m] / both[:, h]
    np.testing.assert_allclose(ratios[0], ratios[1], rtol=0, atol=1e-14)
    f = ratios[1]
    # Each contrast is linear in the released distance vector for a fixed
    # predicted direction ratio. Remove the scale separately in each bin.
    projection = np.zeros((len(f), len(measured)))
    projection[np.arange(len(f)), m] = 1
    projection[np.arange(len(f)), h] = -f
    contrast = projection @ measured
    cov = projection @ covariance @ projection.T
    np.testing.assert_allclose(both @ projection.T, np.zeros((2, len(f))), rtol=0, atol=1e-13)
    observed_f = measured[m] / measured[h]
    gradient = projection.copy()
    gradient[np.arange(len(f)), h] = -observed_f
    gradient /= measured[h, np.newaxis]
    sigmas = np.sqrt(np.diag(gradient @ covariance @ gradient.T))
    return {
        "pairs": [{"spectral_redshift": z, "observed_DM_over_DH": round(float(x), 10),
                   "linearized_marginal_sigma": round(float(dx), 10),
                   "both_benchmarks_DM_over_DH": round(float(t), 10)}
                  for (z, _, _), x, dx, t in zip(pairs, observed_f, sigmas, f, strict=True)],
        "linear_null_contrast": contrast.tolist(),
        "linear_null_covariance": cov.tolist(),
        "linear_null_chi_squared_both_benchmarks": float(contrast @ np.linalg.solve(cov, contrast)),
        "contrasts": len(f),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--verify", action="store_true")
    args = p.parse_args()
    inp = (HERE / "level202-bao.json").read_bytes()
    assert sha256(inp).hexdigest() == INPUT_HASH
    data = json.loads(inp)
    out = {"scope": "Uses DESI's compressed distance estimates and released covariance as reproduced by the Atlas. "
                    "Not a Layer 2 forward prediction or a fit to raw angle and wavelength records. The overlapping "
                    "original and updated surveys are compared separately, not combined.",
           "input_sha256": INPUT_HASH,
           "method": "DM/DH removes the common sound ruler and common expansion normalization. At fixed predicted ratio F, "
                     "DM/rd - F DH/rd is an exact linear contrast of the compressed vector. The displayed error on the "
                     "observed ratio uses first-order propagation with the pair covariance. Isotropic-only bin excluded.",
           "DESI_DR2_methods": "https://arxiv.org/html/2503.14738v3#S3",
           "results": {name: project(data, name) for name in SURVEYS}}
    result = json.dumps(out, indent=2, allow_nan=False) + "\n"
    path = HERE / "layer2-bao-shape.json"
    if args.verify:
        assert result == path.read_text()
    else:
        path.write_text(result)
