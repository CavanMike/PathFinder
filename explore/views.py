from django.contrib import messages
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_safe

from surveys.models import MIN_RESPONSES_FOR_STATS, DegreeProgram

from .forms import CompareForm, ProgramFilterForm
from .models import ExportLog
from .pdf import build_comparison_pdf
from .stats import (
    challenge_counts,
    heatmap,
    program_challenge_rows,
    programs_with_stats,
    rating_distribution,
    sentiment_distribution,
    top_challenge_names,
)


@require_safe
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


@require_safe
def program_list(request):
    """F-05 search and filter programs by name, field of study and year level."""
    form = ProgramFilterForm(request.GET)
    query = field = year = None
    if request.GET and not form.is_valid():
        messages.error(request, "Some filters were not valid, so they were ignored. Please check the form.")
    if form.is_valid():
        query = form.cleaned_data["q"].strip() or None
        field = form.cleaned_data["field"]
        year = form.cleaned_data["year"]
    programs = programs_with_stats(
        year_level=year, field_id=field.pk if field else None, query=query
    )
    return render(request, "explore/program_list.html", {"form": form, "programs": programs, "year": year})


@require_safe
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


@require_safe
def challenge_heatmap(request):
    """F-03 heatmap of the most reported challenges by field of study."""
    challenges, rows = heatmap()
    context = {"challenges": challenges, "rows": rows, "min_responses": MIN_RESPONSES_FOR_STATS}
    return render(request, "explore/heatmap.html", context)


@require_safe
def compare(request):
    """F-06 side-by-side comparison of two different programs."""
    first_id, second_id = request.GET.get("a"), request.GET.get("b")
    if first_id and second_id:
        form = CompareForm(request.GET)
        if not form.is_valid():
            messages.error(request, "Please fix the errors below.")
    else:
        form = CompareForm(initial={"a": first_id, "b": second_id})
        if first_id or second_id:
            messages.error(request, "Choose both programs to compare.")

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


@require_safe
def export_comparison_pdf(request):
    """F-07 download a PDF summary of a two-program comparison. Open to everyone (BR-06)."""
    form = CompareForm(request.GET)
    if not form.is_valid():
        messages.error(request, "Choose two different programs before exporting.")
        return redirect("explore:compare")

    first, second = form.cleaned_data["a"], form.cleaned_data["b"]
    by_id = {p.pk: p for p in programs_with_stats(program_ids=[first.pk, second.pk])}
    rows = []
    for program in (first, second):
        stats = by_id[program.pk]
        row = {
            "name": stats.name,
            "code": stats.code,
            "field": stats.field.name,
            "response_count": stats.response_count,
            "has_data": stats.has_data,
        }
        if stats.has_data:
            row.update(
                avg_satisfaction=stats.avg_satisfaction,
                avg_difficulty=stats.avg_difficulty,
                avg_hours=stats.avg_hours,
                recommend_pct=stats.recommend_pct,
                top_challenges=top_challenge_names(challenge_counts(program_id=program.pk)[program.pk]),
            )
        rows.append(row)

    log = ExportLog.objects.create()  # BR-06: date and programs only
    log.programs.set([first, second])
    generated = timezone.localtime(log.generated_at).strftime("%B %d, %Y %I:%M %p")
    pdf = build_comparison_pdf(rows, generated, MIN_RESPONSES_FOR_STATS)

    response = HttpResponse(pdf, content_type="application/pdf")
    filename = f"pathfinder-{slugify(first.code)}-vs-{slugify(second.code)}.pdf"
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response