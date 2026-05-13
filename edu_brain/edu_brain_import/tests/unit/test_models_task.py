import pytest
from app.models.task import IngestionTask, TaskStatus, TaskType


def test_task_defaults():
    task = IngestionTask(task_name="test", created_by=1)
    assert task.status == TaskStatus.pending
    assert task.task_type == TaskType.single
    assert task.total_files == 0


def test_task_type_enum():
    assert TaskType.single.value == "single"
    assert TaskType.batch.value == "batch"
