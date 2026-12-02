from django import forms
from django.db.models import Q

from .models import ChallengeCategory, DegreeProgram, SurveyResponse


class SurveyResponseForm(forms.ModelForm):
    class Meta:
        model = SurveyResponse
        fields = (
            "program", "year_level", "satisfaction_rating", "difficulty_rating",
            "would_recommend", "avg_study_hours", "challenges", "key_learnings", "advice",
        )
        labels = {
            "program": "Your degree program",
            "year_level": "Year level",
            "satisfaction_rating": "Overall satisfaction",
            "difficulty_rating": "How difficult is the program?",
            "would_recommend": "I would recommend this program to incoming students",
            "avg_study_hours": "Average study hours per week",
            "key_learnings": "Key learnings",
            "advice": "Advice for incoming freshmen",
        }
        help_texts = {
            "avg_study_hours": "A number from 0 to 80.",
            "key_learnings": "Optional. Up to 1000 characters.",
            "advice": "Optional. Up to 1000 characters.",
        }
        widgets = {
            "challenges": forms.CheckboxSelectMultiple,
            "avg_study_hours": forms.NumberInput(attrs={"step": "0.1", "min": "0", "max": "80"}),
            "key_learnings": forms.Textarea(attrs={"rows": 4, "maxlength": 1000}),
            "advice": forms.Textarea(attrs={"rows": 4, "maxlength": 1000}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        if self.instance.pk:
            # ISS-01: a saved response can be moved to another program. Its current
            # program stays in the list even if it was hidden since (BR-12).
            self.fields["program"].queryset = DegreeProgram.objects.filter(
                Q(is_active=True) | Q(pk=self.instance.program_id)
            ).order_by("name")
            self.fields["program"].empty_label = None
            self.fields["program"].help_text = (
                "Changing the program moves this response to the new program's results."
            )
        else:
            self.fields["program"].queryset = DegreeProgram.objects.filter(is_active=True).order_by("name")
            self.fields["program"].empty_label = "Choose your program"
        self.fields["challenges"].queryset = ChallengeCategory.objects.order_by("name")
        self.fields["challenges"].label = "Challenges you face"
        self.fields["challenges"].help_text = "Optional. Tick everything that applies."

    def clean(self):
        cleaned = super().clean()
        program = cleaned.get("program")
        # BR-08: one response per student per program. On an edit, the response
        # being edited is ignored, so keeping the same program is still allowed.
        if self.user and program:
            duplicates = SurveyResponse.objects.filter(owner=self.user, program=program)
            if self.instance.pk:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                self.add_error(
                    "program",
                    "You already submitted a response for this program. Edit your existing response instead.",
                )
        return cleaned
