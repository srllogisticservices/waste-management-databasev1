from django.contrib.auth.models import AbstractUser
from django.db import models

from config.common import TimeStampedModel


class Role(TimeStampedModel):
    """ECD system roles for role-based access control."""

    class Code(models.TextChoices):
        SYSTEM_ADMIN = 'system_admin', 'System Administrator'
        ECD_OFFICER = 'ecd_officer', 'ECD Officer'
        PROVINCIAL_OFFICER = 'provincial_officer', 'Provincial Officer'
        MUNICIPAL_OFFICER = 'municipal_officer', 'Municipal Council Officer'
        DATA_ENTRY = 'data_entry', 'Data Entry Officer'
        CONTRACTOR = 'contractor', 'Contractor'
        STAKEHOLDER = 'stakeholder', 'Stakeholder'
        PUBLIC = 'public', 'Public User'

    name = models.CharField(max_length=100)
    code = models.CharField(max_length=50, choices=Code.choices, unique=True)
    description = models.TextField(blank=True)
    can_manage_users = models.BooleanField(default=False)
    can_manage_waste_data = models.BooleanField(default=False)
    can_manage_projects = models.BooleanField(default=False)
    can_manage_complaints = models.BooleanField(default=False)
    can_manage_permits = models.BooleanField(default=False)
    can_manage_enforcement = models.BooleanField(default=False)
    can_view_reports = models.BooleanField(default=False)
    can_export_data = models.BooleanField(default=False)
    can_import_data = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class User(AbstractUser, TimeStampedModel):
    role = models.ForeignKey(
        Role,
        on_delete=models.PROTECT,
        related_name='users',
        null=True,
        blank=True,
    )
    phone = models.CharField(max_length=30, blank=True)
    organization = models.CharField(max_length=255, blank=True)
    job_title = models.CharField(max_length=100, blank=True)
    province = models.ForeignKey(
        'geography.Province',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
    )
    municipality = models.ForeignKey(
        'geography.Municipality',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='users',
    )
    is_account_active = models.BooleanField(default=True)
    last_login_ip = models.GenericIPAddressField(null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['last_name', 'first_name']

    def __str__(self):
        return self.get_full_name() or self.username


class UserActivityLog(TimeStampedModel):
    user = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        related_name='activity_logs',
    )
    action = models.CharField(max_length=100)
    resource_type = models.CharField(max_length=100, blank=True)
    resource_id = models.CharField(max_length=50, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    details = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.user} - {self.action}'
