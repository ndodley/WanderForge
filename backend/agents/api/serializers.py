from rest_framework import serializers

from agents.guardrails import (
    GuardrailError, check_budget, check_destination, check_instruction, check_interests, check_start_date,
)
from agents.llm.choices import model_choices


def _guard(check, value):
    """Runs a guardrail check (Phase 3) and turns a block into a normal 400 field error."""
    try:
        result = check(value)
    except GuardrailError as exc:
        raise serializers.ValidationError(str(exc)) from exc
    return value if result is None else result


class PlanRequestSerializer(serializers.Serializer):
    """Validates what the user asks the planner for."""

    destination = serializers.CharField(max_length=200)
    num_days = serializers.IntegerField(min_value=1, max_value=14)
    travelers = serializers.IntegerField(min_value=1, max_value=10, default=1)
    budget = serializers.DecimalField(max_digits=10, decimal_places=2, min_value=0)
    interests = serializers.CharField(max_length=300, required=False, allow_blank=True, default="")
    start_date = serializers.DateField(required=False, allow_null=True, default=None)
    # Model picker: an id from GET /api/agents/models/, e.g. "gemini:gemini-3.6-flash". Empty = default.
    model = serializers.CharField(max_length=120, required=False, allow_blank=True, default="")

    def validate_destination(self, value: str) -> str:
        return _guard(check_destination, value)

    def validate_interests(self, value: str) -> str:
        return _guard(check_interests, value)

    def validate_budget(self, value):
        return _guard(check_budget, value)

    def validate_start_date(self, value):
        return _guard(check_start_date, value)

    def validate_model(self, value: str) -> str:
        if value and value not in {choice.id for choice in model_choices()}:
            raise serializers.ValidationError("Choose one of the available models.")
        return value


class ReviseRequestSerializer(serializers.Serializer):
    """A follow-up edit for a saved trip (Step A6), e.g. "Make day 2 cheaper"."""

    instruction = serializers.CharField(min_length=3, max_length=300, trim_whitespace=True)

    def validate_instruction(self, value: str) -> str:
        return _guard(check_instruction, value)
