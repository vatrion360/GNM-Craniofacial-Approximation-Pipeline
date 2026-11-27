# Replaying an offline fit baseline

Use `scripts/run_baseline.py` from a source checkout to detect changes in offline fit results. The supplied suite contains two synthetic inputs to GNM Head v3.0. The first fits the existing 48 mean-model targets. The second takes the first eight targets and adds 3 mm to the world Y coordinate of Rhinion. Both declare an isotropic `--sigma-n-mm 1 --sigma-t-mm 1` (the second file has no bone positions, so no normals) and run the unified solver (5.3.0a1). Before 5.3.0a1 the suite used fixed regularization 20, and adaptive regularization with local correction and a budget of 150 iterations; the snapshot in `baseline/5.0.0rc10` belongs to that solver and the current one is `baseline/5.3.0a1`. These cases exercise software behavior. Anatomical accuracy requires independent reference data.

## Replay the published snapshot

Run from the repository root. Set the numerical libraries to the same thread counts as the reference run. In PowerShell use `$env:OPENBLAS_NUM_THREADS='1'` and `$env:OMP_NUM_THREADS='1'`.

```sh
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
python scripts/run_baseline.py --suite examples/regression/suite.json --model /path/to/gnm_head.npz --compare baseline/5.0.0rc10
```

The checked-in snapshot uses the solver at commit `25aed352`, Linux x86-64, Python 3.12.14, NumPy 2.3.5, SciPy 1.17.0 and trimesh 5.1.0. Comparison is exact. OS line endings, numerical libraries, CPU and thread settings can affect file hashes or the last digits of a metric. Read the per-case diff before attributing a difference to the solver. The program does not assign an anatomical tolerance.

The checked-in snapshot is a Linux one. On Windows it already differs at about 1e-13 before any code change, so for a change on Windows record a local baseline from the unchanged base commit (`--record`) and compare against that, with the same BLAS thread settings as the recording (an `OPENBLAS_NUM_THREADS=1` replay of a baseline recorded without it differs in the last digit of `scale`). The unified landmark catalog was checked this way: the two cases matched the local baseline recorded before the change.

## Record a local suite

Create a UTF-8 JSON object. Each key names a replay case. Each value is an array of arguments accepted by the offline CLI. For example, the value `["--input", "case/markers.csv", "--skull", "case/skull.stl", "--sigma-n-mm", "1", "--sigma-t-mm", "1"]` requests one case. Relative input paths resolve beside the suite JSON. Use the shared `--model` on the runner. Leave all output paths to the runner. Represent each prior or tissue-table scenario as a separate single fit.

```sh
python scripts/run_baseline.py --suite /path/to/suite.json --model /path/to/gnm_head.npz --record /path/to/new-baseline
```

All fits must return success before the new directory is created. Each fit writes into a temporary directory that is removed after its report is read. The snapshot retains the effective settings, input and geometry file hashes, marker and displacement metrics in mm, selected lambda, scale and convergence flag. The software and numerical environment from the first fit are saved separately in `environment.json`. Keep baselines with real case identifiers or operator-supplied settings private.

Exit code 0 means the baseline was recorded or matched. Code 1 prints a diff for changed, added or missing cases. Code 2 reports a configuration, fit or file error. Record to a new directory to review a candidate baseline alongside the old one.
