import pytest

from app.models.task import IngestionTask, TaskStatus


class TestIngestionTask:
    def test_default_status_is_pending(self, async_db):
        task = IngestionTask(task_name="Test", created_by=1)
        assert task.status == TaskStatus.pending

    def test_status_enum_values(self):
        valid = {"pending", "processing", "partial_success", "success", "failed"}
        assert {s.value for s in TaskStatus} == valid

    def test_default_counts_are_zero(self, async_db):
        task = IngestionTask(task_name="Test", created_by=1)
        assert task.total_files == 0
        assert task.success_files == 0
        assert task.failed_files == 0
        assert task.retry_files == 0
