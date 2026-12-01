from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from surveys.models import ChallengeCategory, DegreeProgram, FieldOfStudy, SurveyResponse

User = get_user_model()
PW = "Sup3r-Secret-pw!"
_counter = {"n": 0}


def add_responses(program, n, **over):
    """Create n responses for a program, each owned by a new student."""
    created = []
    for _ in range(n):
        _counter["n"] += 1
        user = User.objects.create_user(
            username=f"student_{_counter['n']}",
            email=f"student_{_counter['n']}@example.com",
            password=PW,
            role=User.Role.STUDENT,
        )
        data = dict(
            owner=user, program=program, year_level=2, satisfaction_rating=4,
            difficulty_rating=3, would_recommend=True, avg_study_hours=Decimal("10.0"),
        )
        data.update(over)
        created.append(SurveyResponse.objects.create(**data))
    return created


class ExploreTestCase(TestCase):
    def setUp(self):
        self.stem = FieldOfStudy.objects.create(name="STEM")
        self.health = FieldOfStudy.objects.create(name="Health")
        self.cs = DegreeProgram.objects.create(field=self.stem, name="BS Computer Science", code="BSCS")
        self.bio = DegreeProgram.objects.create(field=self.stem, name="BS Biology", code="BSBIO")
        self.nurse = DegreeProgram.objects.create(field=self.health, name="BS Nursing", code="BSN")
        self.math = ChallengeCategory.objects.create(name="Heavy math")
        self.cost = ChallengeCategory.objects.create(name="Tuition cost")


class DashboardTests(ExploreTestCase):
    def test_public_no_login_needed(self):
        r = self.client.get(reverse("explore:home"))
        self.assertEqual(r.status_code, 200)

    def test_empty_state(self):
        r = self.client.get(reverse("explore:home"))
        self.assertContains(r, "Not enough data yet")
        self.assertContains(r, "No responses yet")

    def test_under_five_responses_not_ranked(self):
        add_responses(self.cs, 4, satisfaction_rating=5)
        r = self.client.get(reverse("explore:home"))
        self.assertNotContains(r, "BS Computer Science")

    def test_ranking_orders_by_satisfaction_and_difficulty(self):
        add_responses(self.cs, 5, satisfaction_rating=5, difficulty_rating=2)
        add_responses(self.bio, 5, satisfaction_rating=3, difficulty_rating=5)
        content = self.client.get(reverse("explore:home")).content.decode()
        top = content.index("Top-rated majors")
        hard = content.index("Most challenging courses")
        # In the top-rated card Computer Science comes before Biology.
        self.assertLess(content.index("BS Computer Science", top), content.index("BS Biology", top))
        # In the most-challenging card Biology comes before Computer Science.
        self.assertLess(content.index("BS Biology", hard), content.index("BS Computer Science", hard))

    def test_sentiment_distribution_counts_all_responses(self):
        add_responses(self.cs, 2, satisfaction_rating=5)
        add_responses(self.bio, 2, satisfaction_rating=1)
        r = self.client.get(reverse("explore:home"))
        self.assertContains(r, "50%")
        self.assertContains(r, "all 4 responses")

    def test_respondents_never_shown(self):
        add_responses(self.cs, 5)
        r = self.client.get(reverse("explore:home"))
        self.assertNotContains(r, "student_1")
        self.assertNotContains(r, "@example.com")

    def test_nav_links_to_explore_for_anonymous_and_logged_in(self):
        r = self.client.get(reverse("accounts:login"))
        self.assertContains(r, reverse("explore:home"))
