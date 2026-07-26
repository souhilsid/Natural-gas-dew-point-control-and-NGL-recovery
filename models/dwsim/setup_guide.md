# DWSIM Setup Guide

Use separate `.dwxmz` files for the three technologies:

- `mechanical_refrigeration.dwxmz`
- `jt_expansion.dwxmz`
- `turboexpander.dwxmz`

Required object tags should match `config/dwsim_objects.yaml`. At minimum:

- Material streams: `FEED`, `SALES-GAS`, `NGL`, optional `VENT`
- Separator: `SEP-LT`
- JT valve: `VALVE-JT`
- Turboexpander: `EXP-01`
- Recompressor: `COMP-REC`
- Refrigeration compressor: `COMP-REF`
- Product compressor: `COMP-PROD`
- Feed/effluent exchanger: `HX-01`
- Chiller: `CHILLER-01`

Use Peng-Robinson as the default thermodynamic package. Define the feed composition in mole fractions and verify that the fractions sum to 1.0.

Before automation:

1. Open each flowsheet manually.
2. Confirm convergence with the base operating point.
3. Check sales-gas pressure, temperature, and hydrocarbon dew point.
4. Export stream and equipment results to CSV if direct automation is unavailable.
5. Save the `.dwxmz` files in `models/dwsim`.
6. Run `python scripts/inspect_dwsim_api.py` so the adapter can be implemented from verified local DLLs and examples.

The current real adapter deliberately raises an error until local DWSIM automation APIs are inspected.

