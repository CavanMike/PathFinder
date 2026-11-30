from django.contrib import admin

from .models import ChallengeCategory, DegreeProgram, FieldOfStudy

# SurveyResponse is deliberately NOT registered: admins must not browse or edit
# individual student responses or see who owns them (BR-02, BR-09).


@admin.register(FieldOfStudy)
class FieldOfStudyAdmin(admin.ModelAdmin):
    search_fields = ("name",)


@admin.register(DegreeProgram)
class DegreeProgramAdmin(admin.ModelAdmin):
    list_display = ("name", "code", "field", "is_active")
    list_filter = ("field", "is_active")
    search_fields = ("name", "code")


@admin.register(ChallengeCategory)
class ChallengeCategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)
