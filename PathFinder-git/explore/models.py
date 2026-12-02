from django.db import models

from surveys.models import DegreeProgram


class ExportLog(models.Model):
    """BR-06: every PDF export is logged with its date and the programs included.

    Deliberately has no user and no IP address, so exports are anonymous too.
    """

    file_format = models.CharField(max_length=10, default="PDF")
    generated_at = models.DateTimeField(auto_now_add=True)
    programs = models.ManyToManyField(DegreeProgram, related_name="exports")

    class Meta:
        ordering = ["-generated_at"]

    def __str__(self):
        return f"{self.file_format} export #{self.pk}"
