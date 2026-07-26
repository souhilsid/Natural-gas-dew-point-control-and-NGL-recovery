# DWSIM-openLCA Comparative Assessment and Optimization of Natural-Gas Dew-Point Control and NGL Recovery

This project integrates DWSIM process simulation results, Python inventory processing, and openLCA impact assessment for three natural-gas processing configurations:

- Mechanical refrigeration
- Joule-Thomson expansion
- Turboexpander-based recovery

The default functional unit is **1,000 kg of on-specification sales gas** delivered at the configured outlet pressure, temperature, and hydrocarbon dew-point target. The default hydrocarbon dew-point target is a project assumption, not a Qatar pipeline specification.

Environmental results are screening-level estimates based on DWSIM foreground calculations and ELCD 3.2 European background datasets. The results are intended primarily for comparative process evaluation and do not represent a verified Qatar-specific life-cycle assessment.

## Results Snapshot

![NGL recovery process comparison dashboard](outputs/figures/process_comparison_presentation_dashboard.png)

Latest generated base-case results are available in `outputs/tables/scenario_results.csv`.

Key points from the current run:

- Mechanical refrigeration achieved the lowest hydrocarbon dew point in the tested cases: `-13.54 deg C`.
- JT expansion showed the highest sales-gas recovery, but did not meet the configured hydrocarbon dew-point target.
- Turboexpander recovery reduced impacts versus JT expansion in the current configuration, but still did not meet the configured dew-point target.
- The LCA comparison chart uses `ReCiPe 2016 Midpoint (H)` with the openLCA normalisation set `World (2010) H`.
- Normalized LCA chart values are calculated as `characterized LCIA result / ReCiPe normalisation factor x 1,000`.

## Current implementation status

Implemented:

- Project scaffold and YAML templates
- Environment and installation detection scripts
- openLCA IPC connection check configured for port `8000`
- Conservative DWSIM API inspection script
- Typed result schemas
- Unit-safe normalization, mass balance, allocation, and parameter mapping
- Real DWSIM adapter using the verified local `DWSIM.Automation.Automation3` API
- Direct hydrocarbon dew-point extraction from DWSIM via the property-package dew-point method when running real base cases
- Real openLCA IPC calculation path using configured product systems and LCIA method
- Mock DWSIM and mock openLCA adapters for tests only
- Mock base-case workflow for software validation only
- CSV, JSON, Excel, HTML, and figure outputs from real DWSIM/openLCA base cases
- Unit tests that run without DWSIM or openLCA

Real execution does not use synthetic fallback. If the configured DWSIM files, DWSIM object tags, openLCA product systems, or LCIA method are missing, the command fails with a clear error.

## Setup

Preferred Windows setup:

```powershell
cd "C:\Users\aisci\Downloads\LNG project\dwsim_openlca_ngl_project"
py -3.11 -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
```

If Python 3.11 is unavailable, the mock workflow can run on newer Python versions, but DWSIM automation through `pythonnet` may require Python 3.11 or 3.12.

## Commands

```powershell
python -m dwsim_openlca detect
python -m dwsim_openlca inspect-dwsim
python -m dwsim_openlca test-openlca
python -m dwsim_openlca discover-providers
python scripts\create_dwsim_flowsheets.py
python scripts\setup_openlca_foreground.py
python scripts\check_openlca_foreground.py
python -m dwsim_openlca run-base-cases
python -m dwsim_openlca run-mock-base-cases
python -m dwsim_openlca report
pytest
```

The openLCA IPC server is configured in `config/openlca.yaml`. This workspace uses port `8000` by default.

## Real Setup Status

- Created DWSIM `.dwxmz` files at:
  - `models/dwsim/mechanical_refrigeration.dwxmz`
  - `models/dwsim/jt_expansion.dwxmz`
  - `models/dwsim/turboexpander.dwxmz`
- Created openLCA foreground flows, processes, and product systems through IPC.
- openLCA must be running with the target ELCD database open and IPC server enabled on port `8000` for reruns.

Current live checks:

- DWSIM automation loads under `.venv` Python 3.12 and reports DWSIM `10.1.9691.20355`.
- openLCA IPC is reachable on port `8000`.
- LCIA method `ReCiPe 2016 Midpoint (H)` exists.
- The three configured sales-gas product systems exist and real base-case calculation completed.
