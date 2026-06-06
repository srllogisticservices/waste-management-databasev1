from django.conf import settings
from django.db import models

from config.common import SoftDeleteModel, TimeStampedModel


class WasteType(TimeStampedModel):
    class Category(models.TextChoices):
        RECYCLABLE = 'Recyclable Waste', 'Recyclable Waste'
        ORGANIC = 'Organic Waste', 'Organic Waste'
        HAZARDOUS = 'Hazardous Waste', 'Hazardous Waste'
        HEALTHCARE = 'Healthcare Waste', 'Healthcare Waste'
        AGRICULTURAL = 'Agricultural Waste', 'Agricultural Waste'
        MARINE = 'Marine Waste', 'Marine Waste'
        CONSTRUCTION = 'Construction & Demolition Waste', 'Construction & Demolition Waste'

    HAZARDOUS_CATEGORIES = {Category.HAZARDOUS, Category.HEALTHCARE}

    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=30, unique=True, blank=True)
    category = models.CharField(
        max_length=100,
        choices=Category.choices,
        blank=True,
    )
    description = models.TextField(blank=True)
    is_hazardous = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['code', 'name']

    def save(self, *args, **kwargs):
        if not self.code:
            from waste_data.code_generators import generate_waste_type_code
            self.code = generate_waste_type_code()
        if self.category in self.HAZARDOUS_CATEGORIES:
            self.is_hazardous = True
        elif self.category:
            self.is_hazardous = False
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.code} - {self.name}' if self.code else self.name


class WasteRecord(SoftDeleteModel, TimeStampedModel):
    class DisposalMethod(models.TextChoices):
        LANDFILL = 'landfill', 'Landfill'
        RECYCLING = 'recycling', 'Recycling'
        COMPOSTING = 'composting', 'Composting'
        INCINERATION = 'incineration', 'Incineration'
        REUSE = 'reuse', 'Reuse'
        OTHER = 'other', 'Other'

    reference_number = models.CharField(max_length=50, unique=True, blank=True)
    waste_type = models.ForeignKey(
        WasteType,
        on_delete=models.PROTECT,
        related_name='records',
    )
    quantity = models.DecimalField(max_digits=14, decimal_places=3)
    unit = models.CharField(max_length=20, default='tonnes')
    waste_source = models.CharField(max_length=255)
    disposal_method = models.CharField(max_length=30, choices=DisposalMethod.choices)
    collection_location = models.CharField(max_length=255)
    collection_date = models.DateField()
    province = models.ForeignKey(
        'geography.Province',
        on_delete=models.PROTECT,
        related_name='waste_records',
    )
    municipality = models.ForeignKey(
        'geography.Municipality',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='waste_records',
    )
    ward = models.ForeignKey(
        'geography.Ward',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='waste_records',
    )
    disposal_site = models.ForeignKey(
        'geography.DisposalSite',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='waste_records',
    )
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='waste_records_entered',
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-collection_date', '-created_at']

    def save(self, *args, **kwargs):
        if not self.reference_number and self.waste_type_id:
            waste_type = self.waste_type
            if waste_type is None:
                waste_type = WasteType.objects.get(pk=self.waste_type_id)
            from waste_data.code_generators import generate_waste_record_reference
            self.reference_number = generate_waste_record_reference(waste_type)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.reference_number or f'WasteRecord #{self.pk}'


class PendingCsvImport(TimeStampedModel):
    class Status(models.TextChoices):
        AWAITING_APPROVAL = 'awaiting_approval', 'Awaiting Approval'
        VALIDATION_FAILED = 'validation_failed', 'Validation Failed'
        APPROVED_FOR_IMPORT = 'approved_for_import', 'Approved for Import'
        REJECTED = 'rejected', 'Rejected'
        IMPORTED_SUCCESSFULLY = 'imported_successfully', 'Imported Successfully'
        IMPORT_FAILED = 'import_failed', 'Import Failed'

    module = models.CharField(max_length=50, default='waste-records')
    original_filename = models.CharField(max_length=255)
    uploaded_file = models.FileField(upload_to='pending_imports/%Y/%m/')
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='csv_uploads',
    )
    status = models.CharField(
        max_length=30,
        choices=Status.choices,
        default=Status.AWAITING_APPROVAL,
    )
    row_count = models.PositiveIntegerField(default=0)
    missing_columns = models.JSONField(default=list, blank=True)
    validation_errors = models.JSONField(default=dict, blank=True)
    review_summary = models.JSONField(default=dict, blank=True)
    import_result = models.JSONField(default=dict, blank=True)
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='csv_import_reviews',
    )
    reviewed_at = models.DateTimeField(null=True, blank=True)
    review_notes = models.TextField(blank=True)
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='csv_import_approvals',
    )
    approved_at = models.DateTimeField(null=True, blank=True)
    approval_remarks = models.TextField(blank=True)
    rejection_remarks = models.TextField(blank=True)
    imported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='csv_import_executions',
    )
    imported_at = models.DateTimeField(null=True, blank=True)
    import_remarks = models.TextField(blank=True)
    records_imported = models.PositiveIntegerField(default=0)
    records_updated = models.PositiveIntegerField(default=0)
    records_skipped = models.PositiveIntegerField(default=0)
    records_failed = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.original_filename} ({self.get_status_display()})'


class WasteRecordAttachment(TimeStampedModel):
    waste_record = models.ForeignKey(
        WasteRecord,
        on_delete=models.CASCADE,
        related_name='attachments',
    )
    file = models.FileField(upload_to='waste_records/%Y/%m/')
    description = models.CharField(max_length=255, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )

    def __str__(self):
        return f'Attachment for {self.waste_record.reference_number}'
