from collections import Counter, defaultdict

from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Avg, Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from accounts.decorators import role_required

from .forms import SurveyResponseForm
from .models import MIN_RESPONSES_FOR_STATS, DegreeProgram, SurveyResponse

User = get_user_model()


def _own_response_or_404(request, pk):
    """BR-09: students only ever reach their own responses. Someone else's id is a 404."""
    return get_object_or_404(
        SurveyResponse.objects.select_related("program__field"), pk=pk, owner=request.user
    )


@role_required(User.Role.STUDENT)
def response_list(request):
    responses = SurveyResponse.objects.filter(owner=request.user).select_related("program")
    return render(request, "surveys/response_list.html", {"responses": responses})


@role_required(User.Role.STUDENT)
def response_create(request):
    if request.method == "POST":
        form = SurveyResponseForm(request.POST, user=request.user)
        if form.is_valid():
            response = form.save(commit=False)
            response.owner = request.user
            response.save()
            form.save_m2m()
            messages.success(request, "Thank you! Your survey response was saved.")
            return redirect("surveys:detail", pk=response.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = SurveyResponseForm(user=request.user)
    return render(request, "surveys/response_form.html", {"form": form, "is_edit": False})


@role_required(User.Role.STUDENT)
def response_detail(request, pk):
    response = _own_response_or_404(request, pk)
    return render(request, "surveys/response_detail.html", {"response": response})


@role_required(User.Role.STUDENT)
def response_edit(request, pk):
    response = _own_response_or_404(request, pk)
    if request.method == "POST":
        form = SurveyResponseForm(request.POST, instance=response, user=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your response was updated.")
            return redirect("surveys:detail", pk=response.pk)
        messages.error(request, "Please fix the errors below.")
    else:
        form = SurveyResponseForm(instance=response, user=request.user)
    return render(
        request, "surveys/response_form.html", {"form": form, "is_edit": True, "response": response}
    )


@role_required(User.Role.STUDENT)
def response_delete(request, pk):
    response = _own_response_or_404(request, pk)
    if request.method == "POST":
        response.delete()
        messages.success(request, "Your response was deleted.")
        return redirect("surveys:list")
    return render(request, "surveys/response_confirm_delete.html", {"response": response})


@role_required(User.Role.COUNSELOR, User.Role.ADMIN, User.Role.HIGHSCHOOL)
def program_summary(request):
    """Read-only totals per program. Owners are never shown (BR-02, BR-09)."""
    programs = list(
        DegreeProgram.objects.select_related("field")
        .annotate(
            response_count=Count("responses"),
            recommend_count=Count("responses", filter=Q(responses__would_recommend=True)),
            avg_satisfaction=Avg("responses__satisfaction_rating"),
            avg_difficulty=Avg("responses__difficulty_rating"),
            avg_hours=Avg("responses__avg_study_hours"),
        )
        .order_by("field__name", "name")
    )

    challenge_counts = defaultdict(Counter)
    for program_id, challenge_name in SurveyResponse.objects.values_list("program_id", "challenges__name"):
        if challenge_name:
            challenge_counts[program_id][challenge_name] += 1

    for program in programs:
        # BR-03: statistics only appear with enough responses.
        program.has_data = program.response_count >= MIN_RESPONSES_FOR_STATS
        if program.has_data:
            program.recommend_pct = round(100 * program.recommend_count / program.response_count)
            program.top_challenges = [name for name, _ in challenge_counts[program.pk].most_common(3)]

    return render(
        request,
        "surveys/summary.html",
        {"programs": programs, "min_responses": MIN_RESPONSES_FOR_STATS},
    )
