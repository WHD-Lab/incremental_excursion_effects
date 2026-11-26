"""Exercise output provenance/rendering using fixed summaries, without study draws."""

import hashlib
import json
import shlex
import sys

import numpy as np
import pytest

from aim1_simulation_example import simulate_future_path_motivation as motivation


@pytest.mark.parametrize("skip_plots", [False, True])
@pytest.mark.parametrize("horizon", [1, 3])
def test_manifest_reproduces_custom_output_and_plot_mode(tmp_path, monkeypatch, skip_plots, horizon):
    out = tmp_path / "review output with 'quotes' and $characters"
    argv = [
        "simulate_future_path_motivation.py", "--n", "4", "--t", str(horizon),
        "--r", "2", "--seed", "7", "--directions", "personalized,common",
        "--out", str(out),
    ]
    if skip_plots:
        argv.append("--skip-plots")
    monkeypatch.setattr(sys, "argv", argv)

    def fixed_replicate(rng, cfg, exact, names):
        metrics = {key: 0.01 for _, key, _ in motivation.ROWS}
        curves = {name: exact["truth"][name].copy() for name in names}
        return metrics, curves

    monkeypatch.setattr(motivation, "replicate", fixed_replicate)
    motivation.main()

    manifest = json.loads((out / "run_manifest.json").read_text())
    expected = ["python3", "aim1_simulation_example/" + argv[0], *argv[1:]]
    assert manifest["command_argv"] == expected
    assert shlex.split(manifest["command"]) == expected
    assert manifest["config"]["replicates"] == 2
    for relative_path, expected_hash in manifest["outputs"].items():
        assert hashlib.sha256((out / relative_path).read_bytes()).hexdigest() == expected_hash
    pdf = out / "figures" / "sim_future_path_effects.pdf"
    assert pdf.exists() is (not skip_plots)
    if not skip_plots:
        assert pdf.read_bytes().startswith(b"%PDF-")


@pytest.mark.parametrize("arguments", [
    ["--n", "0"], ["--t", "0"], ["--r", "1", "--skip-plots"],
    ["--directions", "common,common,personalized"], ["--directions", ""],
])
def test_invalid_run_cannot_fit_or_write_outputs(tmp_path, monkeypatch, arguments):
    out = tmp_path / "invalid"
    monkeypatch.setattr(sys, "argv", ["motivation", "--out", str(out), *arguments])

    def forbidden(*args, **kwargs):
        pytest.fail("Invalid arguments must stop before any exact or sampled calculation")

    monkeypatch.setattr(motivation, "exact", forbidden)
    monkeypatch.setattr(motivation, "replicate", forbidden)
    with pytest.raises(SystemExit) as error:
        motivation.main()
    assert error.value.code == 2
    assert not out.exists()


def test_populated_output_is_preserved_before_simulation(tmp_path, monkeypatch):
    saved = tmp_path / "tables" / "sim_summary.csv"
    saved.parent.mkdir()
    saved.write_bytes(b"reviewed previous results\n")
    monkeypatch.setattr(sys, "argv", ["motivation", "--out", str(tmp_path)])
    monkeypatch.setattr(motivation, "exact", lambda *args: pytest.fail("Must not start a study"))
    with pytest.raises(SystemExit) as error:
        motivation.main()
    assert error.value.code == 2
    assert saved.read_bytes() == b"reviewed previous results\n"
    assert sorted(p.relative_to(tmp_path).as_posix() for p in tmp_path.rglob("*") if p.is_file()) == ["tables/sim_summary.csv"]


def test_nonfinite_replicate_cannot_publish_results(tmp_path, monkeypatch):
    out = tmp_path / "nonfinite"
    monkeypatch.setattr(sys, "argv", ["motivation", "--n", "4", "--t", "1", "--r", "2", "--out", str(out)])
    monkeypatch.setattr(motivation, "replicate", lambda *args: ({"cee_state0": np.nan}, {}))
    with pytest.raises(RuntimeError, match="Replicate 1 has nonfinite summaries"):
        motivation.main()
    assert not out.exists()


def test_flat_finite_curves_still_produce_a_plot(tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["motivation", "--n", "4", "--t", "3", "--r", "2", "--out", str(tmp_path)])

    def fixed_replicate(rng, cfg, exact, names):
        return ({key: 0. for _, key, _ in motivation.ROWS},
                {name: np.zeros(cfg["horizon"]) for name in names})

    monkeypatch.setattr(motivation, "replicate", fixed_replicate)
    motivation.main()
    assert (tmp_path / "figures/sim_future_path_effects.pdf").read_bytes().startswith(b"%PDF-")
    assert (tmp_path / "run_manifest.json").is_file()
