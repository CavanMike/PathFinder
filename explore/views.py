from django.shortcuts import get_object_or_404, render

from surveys.models import MIN_RESPONSES_FOR_STATS, DegreeProgram

from .forms import CompareForm, ProgramFilterForm
from .stats import (
    challenge_counts,
    heatmap,
    program_challenge_rows,
    programs_with_stats,
    rating_distribution,
    sentiment_distribution,
    top_challenge_names,
)


def home(request):
    """F-01 public dashboard: no login needed (BR-13)."""
    programs = programs_with_stats()
    rated = [p for p in programs if p.has_data]
    sentiment, total_responses = sentiment_distribution()
    context = {
        "top_rated": sorted(rated, key=lambda p: p.avg_satisfaction, reverse=True)[:5],
        "most_challenging": sorted(rated, key=lambda p: p.avg_difficulty, reverse=True)[:5],
        "sentiment": sentiment,
        "total_responses": total_responses,
        "program_count": len(programs),
        "programs_ready": len(rated),
        "min_responses": MIN_RESPONSES_FOR_STATS,
    }
    return render(request, "explore/home.html", context)


def program_list(request):
    """F-05 search and filter programs by name, field of study and year level."""
    form = ProgramFilterForm(request.GET)
    query = field = year = None
    if form.is_valid():
        query = form.cleaned_data["q"].strip() or None
        field = form.cleaned_data["field"]
        year = form.cleaned_data["year"]
    programs = programs_with_stats(
        year_level=year, field_id=field.pk if field else None, query=query
    )
    return render(request, "explore/program_list.html", {"form": form, "programs": programs, "year": year})


def program_detail(request, pk):
    """F-02 satisfaction and rating visualizer for one program."""
    program = get_object_or_404(DegreeProgram, pk=pk)
    stats = programs_with_stats(program_ids=[program.pk])[0]
    context = {"p": stats, "min_responses": MIN_RESPONSES_FOR_STATS}
    if stats.has_data:
        context["satisfaction_rows"] = rating_distribution(program.pk, "satisfaction_rating")
        context["difficulty_rows"] = rating_distribution(program.pk, "difficulty_rating")
        context["challenge_rows"] = program_challenge_rows(program.pk, stats.response_count)
    return render(request, "explore/program_detail.html", context)


def challenge_heatmap(request):
    """F-03 heatmap of the most reported challenges by field of study."""
    challenges, rows = heatmap()
    context = {"challenges": challenges, "rows": rows, "min_responses": MIN_RESPONSES_FOR_STATS}
    return render(request, "explore/heatmap.html", context)


def compare(request):
    """F-06 side-by-side comparison of two different programs."""
    first_id, second_id = request.GET.get("a"), request.GET.get("b")
    if first_id and second_id:
        form = CompareForm(request.GET)
    else:
        form = CompareForm(initial={"a": first_id, "b": second_id})

    context = {"form": form, "min_responses": MIN_RESPONSES_FOR_STATS}
    if first_id and second_id and form.is_valid():
        first, second = form.cleaned_data["a"], form.cleaned_data["b"]
        by_id = {p.pk: p for p in programs_with_stats(program_ids=[first.pk, second.pk])}
        columns = []
        for program in (first, second):
            stats = by_id[program.pk]
            stats.top_challenges = (
                top_challenge_names(challenge_counts(program_id=program.pk)[program.pk]) if stats.has_data else []
            )
            columns.append(stats)
        context["columns"] = columns
    return render(request, "explore/compare.html", context)
