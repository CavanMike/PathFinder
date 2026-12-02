from decimal import Decimal
from unittest import mock

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse

from .models import ChallengeCategory, DegreeProgram, FieldOfStudy, SurveyResponse

User = get_user_model()
PW = "Sup3r-Secret-pw!"


def make_user(username, role):
    return User.objects.create_user(
        username=username, email=f"{username}@example.com", password=PW, role=role
    )


def make_response(owner, program, **over):
    data = dict(
        owner=owner, program=program, year_level=2, satisfaction_rating=4,
        difficulty_rating=3, would_recommend=True, avg_study_hours=Decimal("12.5"),
    )
    data.update(over)
    return SurveyResponse.objects.create(**data)


class SurveyTestCase(TestCase):
    def setUp(self):
        self.field = FieldOfStudy.objects.create(name="STEM")
        self.program = DegreeProgram.objects.create(field=self.field, name="BS Computer Science", code="BSCS")
        self.other_program = DegreeProgram.objects.create(field=self.field, name="BS Biology", code="BSBIO")
        self.math = ChallengeCategory.objects.create(name="Heavy math")
        self.cost = ChallengeCategory.objects.create(name="Tuition cost")
        self.student = make_user("maria_s", User.Role.STUDENT)
        self.other_student = make_user("jose_s", User.Role.STUDENT)
        self.counselor = make_user("coach_c", User.Role.COUNSELOR)
        self.admin = make_user("boss_a", User.Role.ADMIN)
        self.highschool = make_user("hs_h", User.Role.HIGHSCHOOL)

    def payload(self, program=None, challenges=(), **over):
        data = {
            "program": (program or self.program).pk,
            "year_level": 2,
            "satisfaction_rating": 4,
            "difficulty_rating": 3,
            "would_recommend": "on",
            "avg_study_hours": "12.5",
            "key_learnings": "Plan early.",
            "advice": "Ask seniors.",
            "challenges": [c.pk for c in challenges],
        }
        data.update(over)
        return data


class AccessTests(SurveyTestCase):
    def test_anonymous_redirected_to_login(self):
        for name in ("surveys:list", "surveys:create"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302)
            self.assertIn(reverse("accounts:login"), r.url)

    def test_student_pages_forbidden_for_other_roles(self):
        for user in (self.counselor, self.admin, self.highschool):
            self.client.force_login(user)
            for name in ("surveys:list", "surveys:create"):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_summary_forbidden_for_student_allowed_for_staff_roles(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("surveys:summary")).status_code, 403)
        for user in (self.counselor, self.admin, self.highschool):
            self.client.force_login(user)
            self.assertEqual(self.client.get(reverse("surveys:summary")).status_code, 200)

    def test_student_can_open_list_and_form(self):
        self.client.force_login(self.student)
        self.assertEqual(self.client.get(reverse("surveys:list")).status_code, 200)
        self.assertEqual(self.client.get(reverse("surveys:create")).status_code, 200)

    def test_dashboards_link_to_survey_pages(self):
        self.client.force_login(self.student)
        self.assertContains(self.client.get(reverse("dashboard:student")), reverse("surveys:create"))
        self.client.force_login(self.counselor)
        self.assertContains(self.client.get(reverse("dashboard:counselor")), reverse("surveys:summary"))
        self.client.force_login(self.admin)
        self.assertContains(self.client.get(reverse("dashboard:admin")), reverse("surveys:summary"))
        self.client.force_login(self.highschool)
        self.assertContains(self.client.get(reverse("dashboard:highschool")), reverse("surveys:summary"))


class CreateTests(SurveyTestCase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.student)

    def test_create_saves_with_owner_and_challenges(self):
        r = self.client.post(
            reverse("surveys:create"), self.payload(challenges=[self.math, self.cost]), follow=True
        )
        self.assertContains(r, "Your survey response was saved")
        resp = SurveyResponse.objects.get()
        self.assertEqual(resp.owner, self.student)
        self.assertEqual(resp.program, self.program)
        self.assertEqual(resp.avg_study_hours, Decimal("12.5"))
        self.assertTrue(resp.would_recommend)
        self.assertEqual(set(resp.challenges.all()), {self.math, self.cost})

    def test_required_fields(self):
        r = self.client.post(reverse("surveys:create"), {})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Please fix the errors below")
        self.assertEqual(SurveyResponse.objects.count(), 0)

    def test_study_hours_range(self):
        for bad in ("-1", "81", "abc"):
            r = self.client.post(reverse("surveys:create"), self.payload(avg_study_hours=bad))
            self.assertEqual(r.status_code, 200)
        self.assertEqual(SurveyResponse.objects.count(), 0)

    def test_rating_and_year_must_be_in_range(self):
        for over in ({"satisfaction_rating": 9}, {"difficulty_rating": 0}, {"year_level": 7}):
            r = self.client.post(reverse("surveys:create"), self.payload(**over))
            self.assertEqual(r.status_code, 200)
        self.assertEqual(SurveyResponse.objects.count(), 0)

    def test_text_length_limit(self):
        r = self.client.post(reverse("surveys:create"), self.payload(advice="x" * 1001))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(SurveyResponse.objects.count(), 0)

    def test_one_response_per_program(self):
        self.client.post(reverse("surveys:create"), self.payload())
        r = self.client.post(reverse("surveys:create"), self.payload())
        self.assertContains(r, "already submitted a response")
        self.assertEqual(SurveyResponse.objects.count(), 1)
        # A different program is fine.
        self.client.post(reverse("surveys:create"), self.payload(program=self.other_program))
        self.assertEqual(SurveyResponse.objects.count(), 2)

    def test_inactive_program_not_offered(self):
        self.other_program.is_active = False
        self.other_program.save()
        r = self.client.post(reverse("surveys:create"), self.payload(program=self.other_program))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(SurveyResponse.objects.count(), 0)


class OwnRecordsTests(SurveyTestCase):
    def setUp(self):
        super().setUp()
        self.mine = make_response(self.student, self.program)
        self.theirs = make_response(self.other_student, self.program)
        self.client.force_login(self.student)

    def test_list_shows_only_own(self):
        r = self.client.get(reverse("surveys:list"))
        self.assertContains(r, reverse("surveys:detail", args=[self.mine.pk]))
        self.assertNotContains(r, reverse("surveys:detail", args=[self.theirs.pk]))

    def test_cannot_view_edit_or_delete_someone_elses(self):
        for name in ("surveys:detail", "surveys:edit", "surveys:delete"):
            self.assertEqual(self.client.get(reverse(name, args=[self.theirs.pk])).status_code, 404)
        r = self.client.post(reverse("surveys:delete", args=[self.theirs.pk]))
        self.assertEqual(r.status_code, 404)
        self.assertTrue(SurveyResponse.objects.filter(pk=self.theirs.pk).exists())
        r = self.client.post(reverse("surveys:edit", args=[self.theirs.pk]), self.payload(satisfaction_rating=1))
        self.assertEqual(r.status_code, 404)
        self.theirs.refresh_from_db()
        self.assertEqual(self.theirs.satisfaction_rating, 4)

    def test_edit_updates_and_keeps_owner(self):
        r = self.client.post(
            reverse("surveys:edit", args=[self.mine.pk]),
            self.payload(satisfaction_rating=2, challenges=[self.math]),
            follow=True,
        )
        self.assertContains(r, "Your response was updated")
        self.mine.refresh_from_db()
        self.assertEqual(self.mine.satisfaction_rating, 2)
        self.assertEqual(self.mine.owner, self.student)
        self.assertEqual(self.mine.program, self.program)  # saving without changing it keeps the program
        self.assertEqual(list(self.mine.challenges.all()), [self.math])

    # ISS-01: a saved response can be moved to a different program.
    def test_edit_form_offers_programs_with_current_selected(self):
        r = self.client.get(reverse("surveys:edit", args=[self.mine.pk]))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.context["form"].fields["program"].disabled)
        self.assertContains(r, self.other_program.name)
        self.assertEqual(r.context["form"]["program"].value(), self.program.pk)

    def test_edit_can_move_response_to_another_program(self):
        r = self.client.post(
            reverse("surveys:edit", args=[self.mine.pk]),
            self.payload(program=self.other_program, satisfaction_rating=2),
            follow=True,
        )
        self.assertContains(r, "Your response was updated")
        self.mine.refresh_from_db()
        self.assertEqual(self.mine.program, self.other_program)
        self.assertEqual(self.mine.owner, self.student)
        self.assertEqual(self.program.responses.filter(pk=self.mine.pk).count(), 0)
        self.assertEqual(self.other_program.responses.filter(pk=self.mine.pk).count(), 1)

    def test_edit_cannot_move_to_a_program_already_answered(self):
        make_response(self.student, self.other_program)
        r = self.client.post(
            reverse("surveys:edit", args=[self.mine.pk]), self.payload(program=self.other_program)
        )
        self.assertEqual(r.status_code, 200)  # form error, not a crash
        self.assertContains(r, "already submitted a response")
        self.mine.refresh_from_db()
        self.assertEqual(self.mine.program, self.program)

    def test_edit_cannot_move_to_an_inactive_program(self):
        self.other_program.is_active = False
        self.other_program.save()
        r = self.client.post(
            reverse("surveys:edit", args=[self.mine.pk]), self.payload(program=self.other_program)
        )
        self.assertEqual(r.status_code, 200)
        self.mine.refresh_from_db()
        self.assertEqual(self.mine.program, self.program)

    def test_edit_still_works_when_current_program_became_inactive(self):
        self.program.is_active = False  # BR-12: hidden from new surveys, response kept
        self.program.save()
        r = self.client.post(
            reverse("surveys:edit", args=[self.mine.pk]), self.payload(satisfaction_rating=5), follow=True
        )
        self.assertContains(r, "Your response was updated")
        self.mine.refresh_from_db()
        self.assertEqual(self.mine.satisfaction_rating, 5)
        self.assertEqual(self.mine.program, self.program)

    def test_edit_validates(self):
        r = self.client.post(reverse("surveys:edit", args=[self.mine.pk]), self.payload(avg_study_hours="99"))
        self.assertEqual(r.status_code, 200)
        self.mine.refresh_from_db()
        self.assertEqual(self.mine.avg_study_hours, Decimal("12.5"))

    def test_delete_requires_post_and_removes(self):
        self.assertEqual(self.client.get(reverse("surveys:delete", args=[self.mine.pk])).status_code, 200)
        self.assertTrue(SurveyResponse.objects.filter(pk=self.mine.pk).exists())
        r = self.client.post(reverse("surveys:delete", args=[self.mine.pk]), follow=True)
        self.assertContains(r, "Your response was deleted")
        self.assertFalse(SurveyResponse.objects.filter(pk=self.mine.pk).exists())

    def test_deleting_account_deletes_responses(self):
        self.student.delete()
        self.assertFalse(SurveyResponse.objects.filter(pk=self.mine.pk).exists())
        self.assertTrue(SurveyResponse.objects.filter(pk=self.theirs.pk).exists())


class SummaryTests(SurveyTestCase):
    def add_responses(self, n):
        for i in range(n):
            user = make_user(f"resp_user_{i}", User.Role.STUDENT)
            resp = make_response(user, self.program, satisfaction_rating=4, would_recommend=(i % 2 == 0))
            resp.challenges.set([self.math])

    def test_not_enough_data_under_five(self):
        self.add_responses(4)
        self.client.force_login(self.counselor)
        r = self.client.get(reverse("surveys:summary"))
        self.assertContains(r, "Not enough data")
        self.assertNotContains(r, "4.0 / 5")

    def test_stats_shown_at_five(self):
        self.add_responses(5)
        self.client.force_login(self.counselor)
        r = self.client.get(reverse("surveys:summary"))
        self.assertContains(r, "4.0 / 5")
        self.assertContains(r, "Heavy math")
        self.assertContains(r, "60%")  # 3 of 5 recommend

    def test_respondents_are_never_shown(self):
        self.add_responses(5)
        self.client.force_login(self.admin)
        r = self.client.get(reverse("surveys:summary"))
        self.assertNotContains(r, "resp_user_0")
        self.assertNotContains(r, "resp_user_0@example.com")


class ValidationAndErrorHandlingTests(SurveyTestCase):
    """PD3 requirement 2: bad input, bad ids and bad URLs never crash or save bad records."""

    def setUp(self):
        super().setUp()
        self.client.force_login(self.student)
        self.url = reverse("surveys:create")

    def test_bad_values_are_rejected_on_the_server(self):
        bad = [
            {"avg_study_hours": "abc"},
            {"avg_study_hours": "NaN"},
            {"avg_study_hours": "-1"},
            {"avg_study_hours": "80.1"},
            {"year_level": "abc"},
            {"year_level": "7"},
            {"satisfaction_rating": "0"},
            {"difficulty_rating": "6"},
            {"program": "999999"},
            {"program": "not-a-number"},
            {"challenges": ["999999"]},
        ]
        for override in bad:
            data = self.payload()
            data.update(override)  # raw values, so strings like "abc" are posted as-is
            r = self.client.post(self.url, data)
            self.assertEqual(r.status_code, 200, override)  # form shown again, no crash
            self.assertContains(r, "Please fix the errors below.", msg_prefix=str(override))
        self.assertEqual(SurveyResponse.objects.count(), 0)

    def test_hour_limits_are_inclusive(self):
        self.client.post(self.url, self.payload(avg_study_hours="0"))
        self.client.post(self.url, self.payload(program=self.other_program, avg_study_hours="80"))
        self.assertEqual(SurveyResponse.objects.count(), 2)

    def test_unknown_response_ids_give_404_not_a_crash(self):
        for name in ("surveys:detail", "surveys:edit", "surveys:delete"):
            for pk in (999999, 10**30):
                self.assertEqual(self.client.get(reverse(name, args=[pk])).status_code, 404, (name, pk))
        self.assertEqual(self.client.post(reverse("surveys:delete", args=[999999])).status_code, 404)