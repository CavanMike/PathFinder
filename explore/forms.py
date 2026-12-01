from django import forms

from surveys.models import YEAR_LEVEL_CHOICES, FieldOfStudy


class ProgramFilterForm(forms.Form):
    """F-05: search by program name and filter by field of study and year level."""

    q = forms.CharField(
        label="Search by program name",
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={"placeholder": "e.g. Computer Science"}),
    )
    field = forms.ModelChoiceField(
        label="Field of study",
        queryset=FieldOfStudy.objects.order_by("name"),
        required=False,
        empty_label="All fields of study",
    )
    year = forms.TypedChoiceField(
        label="Year level",
        required=False,
        choices=[("", "All year levels")] + YEAR_LEVEL_CHOICES,
        coerce=int,
        empty_value=None,
    )
