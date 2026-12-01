from django.shortcuts import render

from surveys.models import MIN_RESPONSES_FOR_STATS

from .forms import ProgramFilterForm
from .stats import programs_with_stats, sentiment_distribution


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
