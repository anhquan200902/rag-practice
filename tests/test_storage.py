import pytest
import storage
from storage import load_notes, add_task, get_tasks

def test_load_notes_missing_folder(tmp_path):
    result = load_notes(folder=str(tmp_path / 'missing'))
    assert result == []

def test_load_notes_multiple_extensions(tmp_path):
    (tmp_path / 'doc.txt').write_text('hello', encoding='utf-8')
    (tmp_path / 'image.png').write_bytes(b'fake bytes')
    result = load_notes(folder=str(tmp_path))
    assert result == [{"filename": "doc.txt", "content": "hello"}]

def test_get_tasks_json_missing(mock_tasks_file):
    result = get_tasks()
    assert result == []

def test_get_tasks_json_invalid(mock_tasks_file):
    mock_tasks_file.write_text('broken json', encoding='utf-8')
    result = get_tasks()

    assert result == []

def test_add_and_get_tasks_loop(mock_tasks_file):
    add_task('Check pytest functionality', 'High')

    result = get_tasks()
    assert result == [{"title": "Check pytest functionality", "priority": "high"}]

def test_add_double_tasks(mock_tasks_file):
    add_task('Check pytest functionality', 'High')
    add_task('Check if the function appends', 'MEDIUM')
    result = get_tasks()
    assert result == [{"title": "Check pytest functionality", "priority": "high"}, {"title": "Check if the function appends", "priority": "medium"}]