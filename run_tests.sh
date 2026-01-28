#!/bin/bash
cd /app/backend
python -m pytest tests/api/routes/test_worklogs.py::test_list_worklogs_empty -v
python -m pytest tests/api/routes/test_worklogs.py::test_list_worklogs_with_data -v
python -m pytest tests/api/routes/test_worklogs.py::test_list_worklogs_filter_by_status -v
python -m pytest tests/api/routes/test_worklogs.py::test_generate_remittances_permission_denied -v
python -m pytest tests/api/routes/test_worklogs.py::test_generate_remittances_superuser -v
python -m pytest tests/api/routes/test_worklogs.py::test_generate_remittances_aggregates_by_user -v
