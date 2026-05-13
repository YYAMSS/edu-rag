import pytest
from app.models.question import Question, QuestionType


def test_question_types():
    assert QuestionType.single_choice.value == "single_choice"
    assert QuestionType.programming.value == "programming"


def test_question_options():
    q = Question(
        document_id=1, question_code="Q001",
        question_type=QuestionType.single_choice,
        content="What is 2+2?",
        options={"A": "3", "B": "4", "C": "5", "D": "6"},
        answer="B", difficulty=1,
    )
    assert q.options["B"] == "4"
    assert q.difficulty == 1
