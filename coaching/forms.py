from django import forms
from django.contrib.auth import get_user_model
from django.utils import timezone

from .models import Plan, TrainingSession

User = get_user_model()


def _member_label(u):
    return f"{u.get_full_name() or u.username} ({u.username})"


class PlanForm(forms.ModelForm):
    class Meta:
        model = Plan
        fields = ["member", "plan_type", "title", "details"]
        widgets = {
            "details": forms.Textarea(attrs={"rows": 7, "placeholder": "e.g.\nSquats - 3 x 10\nPush-ups - 3 x 15"}),
        }

    def __init__(self, *args, coach=None, **kwargs):
        super().__init__(*args, **kwargs)
        # A coach can only assign plans to members enrolled with them
        self.fields["member"].queryset = User.objects.filter(enrollment__coach=coach)
        self.fields["member"].label_from_instance = _member_label

    def clean_title(self):
        title = self.cleaned_data["title"].strip()
        if len(title) < 3:
            raise forms.ValidationError("Title must be at least 3 characters.")
        return title

    def clean_details(self):
        details = self.cleaned_data["details"].strip()
        if len(details) < 5:
            raise forms.ValidationError("Please add some details (at least 5 characters).")
        return details


class SessionForm(forms.ModelForm):
    class Meta:
        model = TrainingSession
        fields = ["member", "title", "date", "start_time", "end_time", "notes"]
        widgets = {
            "date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}),
            "start_time": forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
            "end_time": forms.TimeInput(format="%H:%M", attrs={"type": "time"}),
        }

    def __init__(self, *args, coach=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.coach = coach
        self.fields["member"].queryset = User.objects.filter(enrollment__coach=coach)
        self.fields["member"].label_from_instance = _member_label

    def clean_date(self):
        date = self.cleaned_data["date"]
        if (self.instance.pk is None or "date" in self.changed_data) and date < timezone.localdate():
            raise forms.ValidationError("Session date cannot be in the past.")
        return date

    def clean(self):
        cleaned = super().clean()
        date = cleaned.get("date")
        start = cleaned.get("start_time")
        end = cleaned.get("end_time")
        if start and end:
            if end <= start:
                self.add_error("end_time", "End time must be later than the start time.")
            elif date and TrainingSession.objects.filter(
                coach=self.coach, date=date, start_time__lt=end, end_time__gt=start
            ).exclude(pk=self.instance.pk).exists():
                self.add_error(None, "You already have a session that overlaps this time slot.")
        return cleaned