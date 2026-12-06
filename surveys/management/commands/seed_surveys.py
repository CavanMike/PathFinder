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
        demo_codes = ["BSCS", "BSIT", "BSA", "BSBA", "BSN", "ABCOM"]
        programs = list(DegreeProgram.objects.filter(code__in=demo_codes).order_by("code"))
        if not programs:
            programs = list(DegreeProgram.objects.order_by("code")[:3])
        challenges = list(ChallengeCategory.objects.order_by("name"))
        learnings = [
            "Start projects early and form a reliable study group.",
            "Understanding fundamentals in Year 1 makes upper-year subjects much easier.",
            "Balancing lab work and exams takes weekly time-blocking.",
            "Consult professors during office hours whenever concepts get tough.",
            "Practical exercises and mock problems help far more than rereading slides.",
        ]
        advices = [
            "Build consistent study habits from the first semester.",
            "Don't hesitate to ask seniors for tips on tough subjects.",
            "Manage your sleep and schedule during midterms and finals.",
            "Keep a backup plan for group projects and start reviewing early.",
            "Focus on learning the concepts deeply instead of memorizing.",
        ]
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
                        "year_level": 1 + ((i + index) % 4),
                        "satisfaction_rating": 2 + ((i + index * 2) % 4),
                        "difficulty_rating": 2 + ((i * (index + 1)) % 4),
                        "would_recommend": (i + index) % 4 != 0,
                        "avg_study_hours": Decimal(10 + 3 * i + index),
                        "key_learnings": learnings[(i + index) % len(learnings)],
                        "advice": advices[(i + index) % len(advices)],
                    },
                )
                if created:
                    response.challenges.set([
                        challenges[(i + index) % len(challenges)],
                        challenges[(i + index + 2) % len(challenges)],
                    ])
        self.stdout.write(self.style.SUCCESS(
            f"Demo students demo_student1 to demo_student5 ready (password: {DEMO_PASSWORD}). "
            f"Each has a response for {len(programs)} programs across all fields of study."
        ))
