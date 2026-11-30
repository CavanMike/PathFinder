"""Load starter data: fields of study, degree programs and challenge categories.

    python manage.py seed_surveys           # starter data only (safe to run twice)
    python manage.py seed_surveys --demo    # also 5 demo student accounts with responses
"""
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from surveys.models import ChallengeCategory, DegreeProgram, FieldOfStudy, SurveyResponse

User = get_user_model()

PROGRAMS = {
    "STEM": [
        ("BS Computer Science", "BSCS"),
        ("BS Information Technology", "BSIT"),
        ("BS Civil Engineering", "BSCE"),
        ("BS Biology", "BSBIO"),
    ],
    "Business": [
        ("BS Accountancy", "BSA"),
        ("BS Business Administration", "BSBA"),
    ],
    "Health": [
        ("BS Nursing", "BSN"),
        ("BS Pharmacy", "BSPHARM"),
    ],
    "Education and Humanities": [
        ("BS Education", "BSED"),
        ("AB Communication", "ABCOM"),
    ],
}

CHALLENGES = [
    "Workload stress",
    "Tuition cost",
    "Heavy math",
    "Lab requirements",
    "Time management",
    "Housing or commuting costs",
]

DEMO_PASSWORD = "Demo-Pass-123!"


class Command(BaseCommand):
    help = "Seed fields of study, degree programs and challenge categories."

    def add_arguments(self, parser):
        parser.add_argument("--demo", action="store_true", help="Also create demo students and responses.")

    def handle(self, *args, **options):
        for field_name, programs in PROGRAMS.items():
            field, _ = FieldOfStudy.objects.get_or_create(name=field_name)
            for name, code in programs:
                DegreeProgram.objects.get_or_create(code=code, defaults={"field": field, "name": name})
        for name in CHALLENGES:
            ChallengeCategory.objects.get_or_create(name=name)
        self.stdout.write(self.style.SUCCESS(
            f"Seeded {FieldOfStudy.objects.count()} fields, {DegreeProgram.objects.count()} programs, "
            f"{ChallengeCategory.objects.count()} challenge categories."
        ))
        if options["demo"]:
            self.create_demo_data()

    def create_demo_data(self):
        programs = list(DegreeProgram.objects.order_by("code")[:3])
        challenges = list(ChallengeCategory.objects.order_by("name"))
        for i in range(1, 6):
            username = f"demo_student{i}"
            user = User.objects.filter(username=username).first()
            if user is None:
                user = User.objects.create_user(
                    username=username,
                    email=f"{username}@example.com",
                    password=DEMO_PASSWORD,
                    role=User.Role.STUDENT,
                    first_name="Demo",
                    last_name=f"Student {i}",
                )
            for index, program in enumerate(programs):
                response, created = SurveyResponse.objects.get_or_create(
                    owner=user,
                    program=program,
                    defaults={
                        "year_level": 1 + (i % 4),
                        "satisfaction_rating": 3 + ((i + index) % 3),
                        "difficulty_rating": 2 + ((i * (index + 1)) % 4),
                        "would_recommend": (i + index) % 4 != 0,
                        "avg_study_hours": Decimal(8 + 3 * i),
                        "key_learnings": "Plan your week early and ask seniors for tips.",
                        "advice": "Build good study habits from the first semester.",
                    },
                )
                if created:
                    response.challenges.set([challenges[(i + index) % len(challenges)], challenges[(i + index + 2) % len(challenges)]])
        self.stdout.write(self.style.SUCCESS(
            f"Demo students demo_student1 to demo_student5 ready (password: {DEMO_PASSWORD}). "
            "Each has a response for 3 programs, so those programs show statistics."
        ))
