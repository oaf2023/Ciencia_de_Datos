Patch applied:
- Added logging and safe detection of concurrent.futures
- Added helper `_override_config_from_env` to override configs via env vars
- Improved `build_engine` with error logging
- Added try/except around `load_schema` pd.read_sql calls
Next: update ColumnDef, df_to_dict, df_tables, build_baseline, compare_server_schema and main to use logging and env-overrides.
