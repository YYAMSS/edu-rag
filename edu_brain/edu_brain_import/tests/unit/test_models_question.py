from app.models.question import Question, QuestionType


class TestQuestionModel:
    def test_question_type_enum(self):
        valid = {"single_choice", "multiple_choice", "true_false", "fill_blank", "short_answer"}
        assert {qt.value for qt in QuestionType} == valid

    def test_question_creation(self):
        q = Question(
            document_id=1, question_code="Q001",
            question_type=QuestionType.single_choice,
            content="What is 2+2?",
        )
        assert q.question_code == "Q001"
        assert q.question_type == QuestionType.single_choice

    def test_options_json_nullable(self):
        q = Question(
            document_id=1, question_code="Q001",
            question_type=QuestionType.multiple_choice,
            content="Choose the correct answers",
            options={"A": "1", "B": "2", "C": "3", "D": "4"},
        )
        assert q.options == {"A": "1", "B": "2", "C": "3", "D": "4"}
