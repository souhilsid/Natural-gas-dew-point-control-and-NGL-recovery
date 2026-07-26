# Troubleshooting

## openLCA connection fails

- Confirm openLCA is running.
- Confirm the IPC server is started on port `8000`.
- Confirm the ELCD database is open.
- Run `python scripts/test_openlca_connection.py`.

## DWSIM is not detected

- Install paths are searched under Program Files and the user AppData folders.
- Set `DWSIM_HOME` or `DWSIM_DIR` to the DWSIM installation directory.
- Run `python scripts/detect_installations.py`.

## Python package install problems

- Prefer Python 3.11 for DWSIM automation through pythonnet.
- The mock workflow can run on Python 3.13, but pythonnet may not be available for that interpreter.

## Results look unrealistic

- Check whether outputs are marked as synthetic mock results.
- Mock outputs are only for workflow validation and report formatting.
- Real interpretation requires DWSIM simulation files, selected ELCD providers, and openLCA calculations.

