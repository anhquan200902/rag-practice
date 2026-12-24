import storage
import pytest


@pytest.fixture
def mock_tasks_file(monkeypatch, tmp_path):
    tasks_file = tmp_path / "tasks.json"
    monkeypatch.setattr(storage, "TASKS_FILE", tasks_file)
    return tasks_file