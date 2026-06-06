from django.conf import settings
from django.db import models

from config.common import ApprovalWorkflowModel, SoftDeleteModel, TimeStampedModel


class Project(ApprovalWorkflowModel, SoftDeleteModel, TimeStampedModel):
    class Status(models.TextChoices):
        PLANNED = 'planned', 'Planned'
        IN_PROGRESS = 'in_progress', 'In Progress'
        ON_HOLD = 'on_hold', 'On Hold'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'

    project_code = models.CharField(max_length=50, unique=True, blank=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    province = models.ForeignKey(
        'geography.Province',
        on_delete=models.PROTECT,
        related_name='projects',
    )
    municipality = models.ForeignKey(
        'geography.Municipality',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='projects',
    )
    location_description = models.TextField(blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    budget_amount = models.DecimalField(max_digits=16, decimal_places=2, null=True, blank=True)
    funding_source = models.CharField(max_length=255, blank=True)
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PLANNED)
    progress_percent = models.PositiveSmallIntegerField(default=0)
    lead_officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='led_projects',
    )
    completion_report = models.FileField(
        upload_to='projects/completion/%Y/%m/',
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ['-start_date', 'name']

    def save(self, *args, **kwargs):
        if not self.project_code:
            from projects.code_generators import generate_project_code
            self.project_code = generate_project_code()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.project_code} - {self.name}'


class ProjectActivity(TimeStampedModel):
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='activities',
    )
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    activity_date = models.DateField()
    status = models.CharField(max_length=50, blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )

    class Meta:
        ordering = ['-activity_date']
        verbose_name_plural = 'project activities'

    def __str__(self):
        return self.title


class ProjectOutput(TimeStampedModel):
    project = models.ForeignKey(
        Project,
        on_delete=models.CASCADE,
        related_name='outputs',
    )
    output_type = models.CharField(max_length=100)
    description = models.TextField()
    quantity = models.CharField(max_length=100, blank=True)
    outcome_notes = models.TextField(blank=True)
    recorded_date = models.DateField()

    class Meta:
        ordering = ['-recorded_date']

    def __str__(self):
        return f'{self.project.project_code} - {self.output_type}'
