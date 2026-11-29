from rest_framework import serializers

from agents.llm.choices import model_choices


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

    def validate_model(self, value: str) -> str:
        if value and value not in {choice.id for choice in model_choices()}:
            raise serializers.ValidationError("Choose one of the available models.")
        return value


class ReviseRequestSerializer(serializers.Serializer):
    """A follow-up edit for a saved trip (Step A6), e.g. "Make day 2 cheaper"."""

    instruction = serializers.CharField(min_length=3, max_length=300, trim_whitespace=True)
