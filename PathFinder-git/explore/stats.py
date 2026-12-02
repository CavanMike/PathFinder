"""Read-only statistics for the public explore pages (F-01 to F-07).

Everything is computed from SurveyResponse rows, but the owner of a response is
never read or returned here (BR-02). A program or field only gets statistics when
it has at least MIN_RESPONSES_FOR_STATS responses in the current selection (BR-03).
"""
from collections import Counter, defaultdict
from math import ceil

from django.db.models import Avg, Count, Q

from surveys.models import (
    DIFFICULTY_CHOICES,
    MIN_RESPONSES_FOR_STATS,
    SATISFACTION_CHOICES,
    ChallengeCategory,
    DegreeProgram,
    FieldOfStudy,
    SurveyResponse,
)


def _all_of(*conditions):
    """AND together the optional Q conditions. Returns None when there are none."""
    combined = Q()
    for condition in conditions:
        if condition is not None:
            combined &= condition
    return combined or None


def _decorate(program):
    """Add display values to a program that was annotated by programs_with_stats."""
    program.has_data = program.response_count >= MIN_RESPONSES_FOR_STATS
    if program.has_data:
        program.recommend_pct = round(100 * program.recommend_count / program.response_count)
        program.satisfaction_pct = round(float(program.avg_satisfaction) * 20)
        program.difficulty_pct = round(float(program.avg_difficulty) * 20)
    return program


def programs_with_stats(year_level=None, field_id=None, query=None, program_ids=None):
    """Programs with response counts and averages, optionally filtered (F-05).

    A year level filter also narrows the responses that are counted, and BR-03 is
    applied to that narrowed count so small groups are never shown.
    """
    in_year = Q(responses__year_level=year_level) if year_level else None
    programs = DegreeProgram.objects.select_related("field")
    if program_ids:
        programs = programs.filter(pk__in=program_ids)
    if field_id:
        programs = programs.filter(field_id=field_id)
    if query:
        programs = programs.filter(Q(name__icontains=query) | Q(code__icontains=query))
    programs = programs.annotate(
        response_count=Count("responses", filter=in_year),
        recommend_count=Count("responses", filter=_all_of(in_year, Q(responses__would_recommend=True))),
        avg_satisfaction=Avg("responses__satisfaction_rating", filter=in_year),
        avg_difficulty=Avg("responses__difficulty_rating", filter=in_year),
        avg_hours=Avg("responses__avg_study_hours", filter=in_year),
    ).order_by("field__name", "name")
    return [_decorate(program) for program in programs]


def challenge_counts(year_level=None, program_id=None):
    """{program_id: Counter({challenge name: number of responses reporting it})}."""
    responses = SurveyResponse.objects.all()
    if year_level:
        responses = responses.filter(year_level=year_level)
    if program_id:
        responses = responses.filter(program_id=program_id)
    counts = defaultdict(Counter)
    for pid, name in responses.values_list("program_id", "challenges__name"):
        if name:
            counts[pid][name] += 1
    return counts


def top_challenge_names(counter, limit=3):
    return [name for name, _ in counter.most_common(limit)]


def sentiment_distribution():
    """Overall satisfaction ratings across every response: (rows, total)."""
    counts = dict(
        SurveyResponse.objects.values_list("satisfaction_rating").annotate(n=Count("id")).order_by()
    )
    total = sum(counts.values())
    rows = []
    for value, label in SATISFACTION_CHOICES:
        n = counts.get(value, 0)
        rows.append({"value": value, "label": label, "count": n, "pct": round(100 * n / total) if total else 0})
    return rows, total


def rating_distribution(program_id, column):
    """How many responses gave each rating (1 to 5) for one program."""
    choices = SATISFACTION_CHOICES if column == "satisfaction_rating" else DIFFICULTY_CHOICES
    counts = dict(
        SurveyResponse.objects.filter(program_id=program_id)
        .values_list(column)
        .annotate(n=Count("id"))
        .order_by()
    )
    total = sum(counts.values())
    return [
        {
            "label": label,
            "count": counts.get(value, 0),
            "pct": round(100 * counts.get(value, 0) / total) if total else 0,
        }
        for value, label in choices
    ]


def program_challenge_rows(program_id, total):
    """Challenges reported for one program with the share of responses that named each."""
    counter = challenge_counts(program_id=program_id)[program_id]
    return [
        {"name": name, "count": n, "pct": round(100 * n / total) if total else 0}
        for name, n in counter.most_common()
    ]


def heatmap():
    """Challenge by field of study grid (F-03): (challenges, rows).

    Each cell is the share of that field's responses that reported the challenge.
    A field with fewer than MIN_RESPONSES_FOR_STATS responses has no cells (BR-03).
    """
    challenges = list(ChallengeCategory.objects.order_by("name"))
    totals = {
        row["program__field_id"]: row["n"]
        for row in SurveyResponse.objects.values("program__field_id").annotate(n=Count("id")).order_by()
    }
    cell_counts = defaultdict(Counter)
    for field_id, challenge_id in SurveyResponse.objects.values_list("program__field_id", "challenges__id"):
        if challenge_id:
            cell_counts[field_id][challenge_id] += 1

    rows = []
    for field in FieldOfStudy.objects.order_by("name"):
        total = totals.get(field.pk, 0)
        has_data = total >= MIN_RESPONSES_FOR_STATS
        cells = []
        if has_data:
            for challenge in challenges:
                n = cell_counts[field.pk][challenge.pk]
                pct = round(100 * n / total)
                level = 0 if n == 0 else max(1, min(5, ceil(pct / 20)))
                cells.append({"challenge": challenge, "count": n, "pct": pct, "level": level})
        rows.append({"field": field, "total": total, "has_data": has_data, "cells": cells})
    return challenges, rows
