from django.db import models

# Create your models here.
from django.conf import settings
from django.db import models


class Enrollment(models.Model):
    """A member enrolled to ONE coach at a time."""
    member = models.OneToOneField(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrollment"
    )
    coach = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="enrolled_members"
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-enrolled_at"]

    def __str__(self):
        return f"{self.member} -> {self.coach}"


class Plan(models.Model):
    """Workout plan or basic meal/nutrition suggestion posted by a coach."""

    class PlanType(models.TextChoices):
        WORKOUT = "WORKOUT", "Workout Plan"
        MEAL = "MEAL", "Meal / Nutrition Suggestion"

    coach = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="created_plans"
    )
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="assigned_plans"
    )
    plan_type = models.CharField(max_length=10, choices=PlanType.choices, default=PlanType.WORKOUT)
    title = models.CharField(max_length=100)
    details = models.TextField(help_text="One item per line, e.g. 'Squats - 3 x 10'.")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_plan_type_display()}: {self.title} ({self.member})"


class TrainingSession(models.Model):
    """A schedule entry on the coach's calendar for an enrolled member."""
    coach = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="coach_sessions"
    )
    member = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="member_sessions"
    )
    title = models.CharField(max_length=100)
    date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    notes = models.CharField(max_length=200, blank=True)

    class Meta:
        ordering = ["date", "start_time"]

    def __str__(self):
        return f"{self.title} - {self.date} {self.start_time:%H:%M}"