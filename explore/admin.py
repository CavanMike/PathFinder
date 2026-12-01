from django.contrib import admin

from .models import ExportLog


@admin.register(ExportLog)
class ExportLogAdmin(admin.ModelAdmin):
    """Read-only list of PDF exports (BR-06)."""

    list_display = ("generated_at", "file_format", "program_codes")
    list_filter = ("file_format",)
    readonly_fields = ("file_format", "generated_at", "programs")

    @admin.display(description="Programs")
    def program_codes(self, obj):
        return ", ".join(program.code for program in obj.programs.all())

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False
