from django.conf import settings
from django.db import models

from config.common import ApprovalWorkflowModel, TimeStampedModel


class ResourceCategory(TimeStampedModel):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class PublicationResource(ApprovalWorkflowModel, TimeStampedModel):
    class ResourceType(models.TextChoices):
        PUBLICATION = 'publication', 'Publication'
        AWARENESS = 'awareness', 'Awareness Material'
        REPORT = 'report', 'Report'
        POLICY = 'policy', 'Policy Document'
        GUIDELINE = 'guideline', 'Guideline'
        OTHER = 'other', 'Other'

    title = models.CharField(max_length=255)
    resource_type = models.CharField(max_length=30, choices=ResourceType.choices)
    category = models.ForeignKey(
        ResourceCategory,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resources',
    )
    description = models.TextField(blank=True)
    file = models.FileField(upload_to='resources/%Y/%m/')
    publication_date = models.DateField(null=True, blank=True)
    author = models.CharField(max_length=200, blank=True)
    tags = models.CharField(max_length=500, blank=True, help_text='Comma-separated tags')
    is_public = models.BooleanField(default=False)
    download_count = models.PositiveIntegerField(default=0)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )

    class Meta:
        ordering = ['-publication_date', 'title']

    def __str__(self):
        return self.title
