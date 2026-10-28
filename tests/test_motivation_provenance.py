"""Exercise output provenance/rendering using fixed summaries, without study draws."""

import hashlib
import json
import shlex
import sys

import pytest

from aim1_simulation_example import simulate_future_path_motivation as motivation


@pytest.mark.parametrize("skip_plots", [False, True])
def test_manifest_reproduces_custom_output_and_plot_mode(tmp_path, monkeypatch, skip_plots):
    out = tmp_path / "review output with 'quotes' and $characters"
    argv = [
        "simulate_future_path_motivation.py", "--n", "4", "--t", "3",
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
