Analysis settings are defined once, in `src/purpleair_reliability/config.py` (seeds, tolerance, reference floor, model parameters,
bootstrap sizes, reading bands, raw-file names). Two environment variables set locations:

- `PURPLEAIR_DATA_ROOT`: folder that holds `raw/` and `processed/` (default `data/`)
- `PURPLEAIR_RESULTS`: folder for outputs (default `results/`)

`config/paths.example.env` shows the variables; copy it and edit if the data are kept outside the repository.
