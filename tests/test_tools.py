from tools import execute_tool
import json
import pytest

def test_get_tasks_empty_1(mock_tasks_file):
    result = execute_tool('get_tasks', '')
    assert json.loads(result) == []

def test_get_tasks_empty_2(mock_tasks_file):
    result = execute_tool('get_tasks', '{}')
    assert json.loads(result) == []

def test_add_task_valid(mock_tasks_file):
    execute_tool('add_task', json.dumps({"title": "Buy milk", "priority": "high"}))
    result = execute_tool('get_tasks', '')
    assert json.loads(result) == [{"title": "Buy milk", "priority": "high"}]

def test_add_task_prio(mock_tasks_file):
    result = execute_tool('add_task', json.dumps({"title": "abc", "priority": "def"}))
    data = json.loads(result)
    assert 'error' in data
    result2 = execute_tool('get_tasks', '')
    assert json.loads(result2) == []

def test_add_malformed_non_dict_json(mock_tasks_file):
    result = execute_tool('add_task', 'bad json')
    data = json.loads(result)
    assert 'error' in data
    result2 = execute_tool('add_task', '[1, 2]')
    data2 = json.loads(result2)
    assert 'error' in data2

def test_unknown_tool(mock_tasks_file):
    result = execute_tool('fadd_task', json.dumps({"title": "Buy milk", "priority": "high"}))
    data = json.loads(result)
    assert 'error' in data