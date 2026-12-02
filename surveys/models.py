"""Student Experience Survey (core feature F-04).

BR-02 (updated): a response keeps a private link to its owner's account so the
owner can view, edit and delete it. The owner is never shown in any dashboard,
summary or export, and no name, student number or IP address is stored with it.
"""
from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

MIN_RESPONSES_FOR_STATS = 5  # BR-03

YEAR_LEVEL_CHOICES = [(n, f"Year {n}") for n in range(1, 7)]
SATISFACTION_CHOICES = [
    (1, "1 - Very dissatisfied"),
    (2, "2 - Dissatisfied"),
    (3, "3 - Neutral"),
    (4, "4 - Satisfied"),
    (5, "5 - Very satisfied"),
]
DIFFICULTY_CHOICES = [
    (1, "1 - Very easy"),
    (2, "2 - Easy"),
    (3, "3 - Moderate"),
    (4, "4 - Hard"),
    (5, "5 - Very hard"),
]


class FieldOfStudy(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "fields of study"

    def __str__(self):
        return self.name


class DegreeProgram(models.Model):
    field = models.ForeignKey(FieldOfStudy, on_delete=models.PROTECT, related_name="programs")
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, unique=True)
    # BR-12: programs with responses are hidden from new surveys, not deleted.
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            # BR-05: a program name is unique within its field of study.
            models.UniqueConstraint(fields=["field", "name"], name="unique_program_name_per_field"),
        ]

    def __str__(self):
        return f"{self.name} ({self.code})"


class ChallengeCategory(models.Model):
    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "challenge categories"

    def __str__(self):
        return self.name


class SurveyResponse(models.Model):
    # BR-07 / BR-09 / BR-14: owned by one student; deleted with the account.
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="survey_responses"
    )
    # BR-01: exactly one program per response.
    program = models.ForeignKey(DegreeProgram, on_delete=models.PROTECT, related_name="responses")
    year_level = models.PositiveSmallIntegerField(choices=YEAR_LEVEL_CHOICES)
    satisfaction_rating = models.PositiveSmallIntegerField(choices=SATISFACTION_CHOICES)
    difficulty_rating = models.PositiveSmallIntegerField(choices=DIFFICULTY_CHOICES)
    would_recommend = models.BooleanField(default=False)
    avg_study_hours = models.DecimalField(
        "average study hours per week",
        max_digits=5,
        decimal_places=1,
        validators=[MinValueValidator(0), MaxValueValidator(80)],
    )
    # BR-11: zero or more challenges; the same one cannot be picked twice.
    challenges = models.ManyToManyField(ChallengeCategory, blank=True, related_name="responses")
    key_learnings = models.CharField(max_length=1000, blank=True)
    advice = models.CharField(max_length=1000, blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            # BR-08: at most one response per student per program.
            models.UniqueConstraint(fields=["owner", "program"], name="one_response_per_student_per_program"),
            # BR-10 again at database level, so bad values cannot be saved even outside the forms.
            models.CheckConstraint(
                condition=models.Q(year_level__gte=1, year_level__lte=6), name="year_level_1_to_6"
            ),
            models.CheckConstraint(
                condition=models.Q(satisfaction_rating__gte=1, satisfaction_rating__lte=5),
                name="satisfaction_1_to_5",
            ),
            models.CheckConstraint(
                condition=models.Q(difficulty_rating__gte=1, difficulty_rating__lte=5),
                name="difficulty_1_to_5",
            ),
            models.CheckConstraint(
                condition=models.Q(avg_study_hours__gte=0, avg_study_hours__lte=80),
                name="study_hours_0_to_80",
            ),
        ]

    def __str__(self):
        # Never include the owner (BR-02).
        return f"Response #{self.pk} for {self.program.code}"