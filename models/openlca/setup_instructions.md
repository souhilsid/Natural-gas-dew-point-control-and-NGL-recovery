# Manual openLCA Setup

1. Open openLCA and open the ELCD 3.2 database that will be used for screening calculations.
2. Import or confirm the installed LCIA method, for example ReCiPe 2016 Midpoint H, EF, or CML.
3. Start the IPC server in openLCA and set the port to `8000`, matching `config/openlca.yaml`.
4. Confirm the database name and LCIA method name exactly as shown in openLCA.
5. Create or confirm a product flow named `Sales gas, on specification`.
6. Create the foreground processes:
   - `Sales gas production - Mechanical refrigeration - DWSIM foreground`
   - `Sales gas production - JT expansion - DWSIM foreground`
   - `Sales gas production - Turboexpander - DWSIM foreground`
7. Use 1 kg sales gas as the process quantitative reference, and use 1,000 kg as the calculation amount.
8. Add numeric parameters for raw gas, electricity, fuel gas, cooling-water makeup, methane to air, fossil CO2 to air, NGL co-product, and wastewater.
9. Select ELCD providers manually for natural gas, electricity, water supply, and wastewater treatment. Do not accept the first search hit without checking geography, process type, and unit.
10. Create product systems for the three foreground processes and check provider links.
11. Avoid automatic links to dummy processes or unintended provider regions.
12. Run one manual calculation and compare the reference amount, units, and selected impact categories.
13. Enter selected process names or UUIDs into `config/openlca.yaml`.
14. Re-run `python scripts/test_openlca_connection.py`.

Python foreground creation/update can be added after the installed openLCA IPC package is inspected. Parameter-update mode is the default once foreground processes exist.

