from django.conf import settings
from django.db import models

from config.common import SoftDeleteModel, TimeStampedModel


class PermitType(TimeStampedModel):
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=30, unique=True)
    description = models.TextField(blank=True)
    requires_renewal = models.BooleanField(default=True)
    default_validity_months = models.PositiveSmallIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class PermitLicense(SoftDeleteModel, TimeStampedModel):
    class RenewalStatus(models.TextChoices):
        NOT_DUE = 'not_due', 'Not Due'
        DUE = 'due', 'Due for Renewal'
        RENEWED = 'renewed', 'Renewed'
        EXPIRED = 'expired', 'Expired'
        REVOKED = 'revoked', 'Revoked'

    permit_number = models.CharField(max_length=100, unique=True, blank=True)
    permit_type = models.ForeignKey(
        PermitType,
        on_delete=models.PROTECT,
        related_name='permits',
    )
    license_holder_name = models.CharField(max_length=255)
    license_holder_id = models.CharField(max_length=100, blank=True)
    organization = models.CharField(max_length=255, blank=True)
    contact_email = models.EmailField(blank=True)
    contact_phone = models.CharField(max_length=30, blank=True)
    issue_date = models.DateField()
    expiry_date = models.DateField()
    renewal_status = models.CharField(
        max_length=20,
        choices=RenewalStatus.choices,
        default=RenewalStatus.NOT_DUE,
    )
    compliance_conditions = models.TextField(blank=True)
    province = models.ForeignKey(
        'geography.Province',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='permits',
    )
    municipality = models.ForeignKey(
        'geography.Municipality',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='permits',
    )
    issued_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='permits_issued',
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-issue_date']

    def save(self, *args, **kwargs):
        if not self.permit_number:
            from permits.code_generators import generate_permit_number
            self.permit_number = generate_permit_number(self.issue_date)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.permit_number


class PermitDocument(TimeStampedModel):
    permit = models.ForeignKey(
        PermitLicense,
        on_delete=models.CASCADE,
        related_name='documents',
    )
    title = models.CharField(max_length=200)
    file = models.FileField(upload_to='permits/%Y/%m/')
    document_type = models.CharField(max_length=100, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )

    def __str__(self):
        return self.title
