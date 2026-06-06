from django.conf import settings
from django.db import models

from config.common import ApprovalWorkflowModel, TimeStampedModel


class IllegalDumpingSite(ApprovalWorkflowModel, TimeStampedModel):
    class CaseStatus(models.TextChoices):
        REPORTED = 'reported', 'Reported'
        UNDER_INVESTIGATION = 'under_investigation', 'Under Investigation'
        NOTICE_ISSUED = 'notice_issued', 'Notice Issued'
        PENALIZED = 'penalized', 'Penalized'
        REMEDIATED = 'remediated', 'Remediated'
        CLOSED = 'closed', 'Closed'

    reference_number = models.CharField(max_length=50, unique=True)
    site_description = models.TextField()
    province = models.ForeignKey(
        'geography.Province',
        on_delete=models.PROTECT,
        related_name='illegal_dumping_sites',
    )
    municipality = models.ForeignKey(
        'geography.Municipality',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='illegal_dumping_sites',
    )
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    reported_date = models.DateField()
    waste_types_observed = models.TextField(blank=True)
    estimated_volume = models.CharField(max_length=100, blank=True)
    case_status = models.CharField(
        max_length=30,
        choices=CaseStatus.choices,
        default=CaseStatus.REPORTED,
    )
    reported_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='dumping_reports',
    )

    class Meta:
        ordering = ['-reported_date']

    def __str__(self):
        return self.reference_number


class DumpingSitePhoto(TimeStampedModel):
    site = models.ForeignKey(
        IllegalDumpingSite,
        on_delete=models.CASCADE,
        related_name='photos',
    )
    photo = models.ImageField(upload_to='enforcement/dumping/%Y/%m/')
    caption = models.CharField(max_length=255, blank=True)
    taken_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f'Photo for {self.site.reference_number}'


class InspectionRecord(TimeStampedModel):
    site = models.ForeignKey(
        IllegalDumpingSite,
        on_delete=models.CASCADE,
        related_name='inspections',
        null=True,
        blank=True,
    )
    inspection_date = models.DateField()
    inspector = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='inspections_conducted',
    )
    findings = models.TextField()
    recommendations = models.TextField(blank=True)
    location = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['-inspection_date']

    def __str__(self):
        return f'Inspection {self.inspection_date}'


class EnforcementNotice(TimeStampedModel):
    site = models.ForeignKey(
        IllegalDumpingSite,
        on_delete=models.CASCADE,
        related_name='notices',
        null=True,
        blank=True,
    )
    notice_number = models.CharField(max_length=100, unique=True)
    recipient_name = models.CharField(max_length=255)
    issue_date = models.DateField()
    compliance_deadline = models.DateField(null=True, blank=True)
    notice_content = models.TextField()
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )

    def __str__(self):
        return self.notice_number


class PenaltyRecord(TimeStampedModel):
    site = models.ForeignKey(
        IllegalDumpingSite,
        on_delete=models.CASCADE,
        related_name='penalties',
        null=True,
        blank=True,
    )
    notice = models.ForeignKey(
        EnforcementNotice,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='penalties',
    )
    penalty_amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=10, default='USD')
    penalty_date = models.DateField()
    payment_status = models.CharField(max_length=50, default='pending')
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-penalty_date']

    def __str__(self):
        return f'Penalty {self.penalty_date}'


class FollowUpAction(TimeStampedModel):
    site = models.ForeignKey(
        IllegalDumpingSite,
        on_delete=models.CASCADE,
        related_name='follow_ups',
    )
    action_date = models.DateField()
    action_description = models.TextField()
    officer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )
    outcome = models.TextField(blank=True)

    class Meta:
        ordering = ['-action_date']

    def __str__(self):
        return f'Follow-up {self.action_date}'
