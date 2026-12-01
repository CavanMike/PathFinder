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


class SearchFilterTests(ExploreTestCase):
    def test_list_is_public_and_shows_all_programs(self):
        r = self.client.get(reverse("explore:programs"))
        self.assertEqual(r.status_code, 200)
        for name in ("BS Computer Science", "BS Biology", "BS Nursing"):
            self.assertContains(r, name)

    def test_search_by_name_and_code(self):
        r = self.client.get(reverse("explore:programs"), {"q": "nurs"})
        self.assertContains(r, "BS Nursing")
        self.assertNotContains(r, "BS Biology")
        r = self.client.get(reverse("explore:programs"), {"q": "bscs"})
        self.assertContains(r, "BS Computer Science")
        self.assertNotContains(r, "BS Nursing")

    def test_filter_by_field_of_study(self):
        r = self.client.get(reverse("explore:programs"), {"field": self.health.pk})
        self.assertContains(r, "BS Nursing")
        self.assertNotContains(r, "BS Computer Science")

    def test_year_filter_changes_counts_and_applies_minimum(self):
        add_responses(self.cs, 5, year_level=2)
        add_responses(self.cs, 4, year_level=1)
        r = self.client.get(reverse("explore:programs"), {"year": 2})
        self.assertContains(r, "4.0 / 5")
        self.assertContains(r, "Year 2 students only")
        # Only 4 first-year responses, so no statistics may be shown for them.
        r = self.client.get(reverse("explore:programs"), {"year": 1})
        self.assertNotContains(r, "4.0 / 5")
        self.assertContains(r, "Not enough data")

    def test_combined_filters(self):
        add_responses(self.cs, 5)
        r = self.client.get(reverse("explore:programs"), {"q": "computer", "field": self.stem.pk, "year": 2})
        self.assertContains(r, "BS Computer Science")
        self.assertNotContains(r, "BS Biology")

    def test_no_match_message(self):
        r = self.client.get(reverse("explore:programs"), {"q": "zzzz"})
        self.assertContains(r, "No programs match these filters")

    def test_invalid_filter_value_shows_error_not_crash(self):
        r = self.client.get(reverse("explore:programs"), {"year": 99})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Select a valid choice")


class RatingVisualizerTests(ExploreTestCase):
    def url(self, program):
        return reverse("explore:detail", args=[program.pk])

    def test_public_and_404_for_unknown_program(self):
        self.assertEqual(self.client.get(self.url(self.cs)).status_code, 200)
        self.assertEqual(self.client.get(reverse("explore:detail", args=[9999])).status_code, 404)

    def test_not_enough_data_hides_charts(self):
        add_responses(self.cs, 3)
        r = self.client.get(self.url(self.cs))
        self.assertContains(r, "Not enough data")
        self.assertNotContains(r, 'class="gauge"')

    def test_gauges_and_bars_with_enough_data(self):
        responses = add_responses(self.cs, 5, satisfaction_rating=4, difficulty_rating=3)
        for response in responses[:3]:
            response.challenges.add(self.math)
        r = self.client.get(self.url(self.cs))
        self.assertContains(r, "--pct: 80")   # satisfaction 4.0 of 5
        self.assertContains(r, "--pct: 60")   # difficulty 3.0 of 5
        self.assertContains(r, "--pct: 100")  # everyone recommends
        self.assertContains(r, "4 - Satisfied")
        self.assertContains(r, "Heavy math")
        self.assertNotContains(r, "Tuition cost")
        self.assertContains(r, "60%")  # 3 of 5 named the challenge

    def test_respondents_never_shown(self):
        add_responses(self.cs, 5)
        r = self.client.get(self.url(self.cs))
        self.assertNotContains(r, "student_")

    def test_list_and_dashboard_link_to_detail(self):
        add_responses(self.cs, 5)
        self.assertContains(self.client.get(reverse("explore:programs")), self.url(self.cs))
        self.assertContains(self.client.get(reverse("explore:home")), self.url(self.cs))


class HeatmapTests(ExploreTestCase):
    def test_public(self):
        self.assertEqual(self.client.get(reverse("explore:heatmap")).status_code, 200)

    def test_field_under_five_responses_not_shown(self):
        add_responses(self.cs, 3)
        r = self.client.get(reverse("explore:heatmap"))
        self.assertContains(r, "Not enough data")
        self.assertNotContains(r, '<td class="heat-cell')  # the legend uses spans, data cells use td

    def test_cells_use_share_of_field_responses(self):
        responses = add_responses(self.cs, 3) + add_responses(self.bio, 2)  # 5 responses in STEM
        for response in responses[:3]:
            response.challenges.add(self.math)
        responses[3].challenges.add(self.cost)
        r = self.client.get(reverse("explore:heatmap"))
        self.assertContains(r, "60%")  # 3 of 5 report heavy math
        self.assertContains(r, "20%")  # 1 of 5 reports tuition cost
        self.assertContains(r, '<td class="heat-cell heat-3" title')
        self.assertContains(r, '<td class="heat-cell heat-1" title')
        self.assertContains(r, "3 of 5 responses")

    def test_stats_function_levels_and_minimum(self):
        from .stats import heatmap

        responses = add_responses(self.cs, 5)
        for response in responses:
            response.challenges.add(self.math)
        challenges, rows = heatmap()
        stem = next(row for row in rows if row["field"] == self.stem)
        health = next(row for row in rows if row["field"] == self.health)
        self.assertTrue(stem["has_data"])
        math_cell = next(c for c in stem["cells"] if c["challenge"] == self.math)
        cost_cell = next(c for c in stem["cells"] if c["challenge"] == self.cost)
        self.assertEqual((math_cell["pct"], math_cell["level"]), (100, 5))
        self.assertEqual((cost_cell["pct"], cost_cell["level"]), (0, 0))
        self.assertFalse(health["has_data"])
        self.assertEqual(health["cells"], [])

    def test_respondents_never_shown(self):
        add_responses(self.cs, 5)
        self.assertNotContains(self.client.get(reverse("explore:heatmap")), "student_")


class CompareTests(ExploreTestCase):
    def get(self, a, b):
        return self.client.get(reverse("explore:compare"), {"a": a, "b": b})

    def test_public_empty_form(self):
        r = self.client.get(reverse("explore:compare"))
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Average satisfaction")

    def test_same_program_twice_is_rejected(self):
        r = self.get(self.cs.pk, self.cs.pk)
        self.assertContains(r, "Choose two different programs.")
        self.assertNotContains(r, "Average satisfaction")

    def test_both_programs_required(self):
        r = self.get(self.cs.pk, "")
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, "Average satisfaction")
        r = self.get(self.cs.pk, 9999)
        self.assertContains(r, "Select a valid choice")

    def test_side_by_side_values(self):
        responses = add_responses(self.cs, 5, satisfaction_rating=5, difficulty_rating=2)
        add_responses(self.bio, 5, satisfaction_rating=3, difficulty_rating=4)
        for response in responses:
            response.challenges.add(self.math)
        r = self.get(self.cs.pk, self.bio.pk)
        self.assertContains(r, "BS Computer Science")
        self.assertContains(r, "BS Biology")
        self.assertContains(r, "5.0 / 5")
        self.assertContains(r, "3.0 / 5")
        self.assertContains(r, "Heavy math")
        self.assertContains(r, "None reported")  # biology has no challenges

    def test_program_without_enough_data(self):
        add_responses(self.cs, 5)
        add_responses(self.bio, 3)
        r = self.get(self.cs.pk, self.bio.pk)
        self.assertContains(r, "4.0 / 5")
        self.assertContains(r, "Not enough data")

    def test_detail_page_links_to_compare_with_program_preselected(self):
        r = self.client.get(reverse("explore:detail", args=[self.cs.pk]))
        self.assertContains(r, f"{reverse('explore:compare')}?a={self.cs.pk}")
        r = self.client.get(reverse("explore:compare"), {"a": self.cs.pk})
        self.assertContains(r, f'<option value="{self.cs.pk}" selected>')

    def test_respondents_never_shown(self):
        add_responses(self.cs, 5)
        add_responses(self.bio, 5)
        self.assertNotContains(self.get(self.cs.pk, self.bio.pk), "student_")
