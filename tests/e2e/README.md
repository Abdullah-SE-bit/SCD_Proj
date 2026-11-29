# tests/e2e

A whole student journey over HTTP through the real services, with model, search and critic replies as fixtures
(`test_e2e_validate.py`, which also covers a search for ideas with the debate's reply as a fixture). Run with `python -m pytest tests/e2e`. No browser is driven here; the screens have
component tests in `services/ui`. Harness tests are in `harness/tests`; schema checks run in `contract-tests`.
