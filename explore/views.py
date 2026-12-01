from django.shortcuts import render

from surveys.models import MIN_RESPONSES_FOR_STATS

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
