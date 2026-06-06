from django.conf import settings
from django.db import models

from config.common import ApprovalWorkflowModel, TimeStampedModel


class Contractor(ApprovalWorkflowModel, TimeStampedModel):
    company_name = models.CharField(max_length=255)
    registration_number = models.CharField(max_length=100, blank=True)
    contact_person = models.CharField(max_length=150)
    phone = models.CharField(max_length=30)
    email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    province = models.ForeignKey(
        'geography.Province',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contractors',
    )
    municipality = models.ForeignKey(
        'geography.Municipality',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contractors',
    )
    user_account = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='contractor_profile',
    )
    is_active = models.BooleanField(default=False)
    performance_notes = models.TextField(blank=True)

    class Meta:
        ordering = ['company_name']

    def __str__(self):
        return self.company_name


class Vehicle(TimeStampedModel):
    contractor = models.ForeignKey(
        Contractor,
        on_delete=models.CASCADE,
        related_name='vehicles',
    )
    registration_number = models.CharField(max_length=50)
    vehicle_type = models.CharField(max_length=100)
    capacity_tonnes = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        unique_together = [['contractor', 'registration_number']]

    def __str__(self):
        return self.registration_number


class CollectionRoute(TimeStampedModel):
    name = models.CharField(max_length=200)
    code = models.CharField(max_length=50, unique=True)
    municipality = models.ForeignKey(
        'geography.Municipality',
        on_delete=models.CASCADE,
        related_name='collection_routes',
    )
    contractor = models.ForeignKey(
        Contractor,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='routes',
    )
    disposal_site = models.ForeignKey(
        'geography.DisposalSite',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='collection_routes',
        help_text='Landfill or disposal destination for this route',
    )
    waste_type = models.ForeignKey(
        'waste_data.WasteType',
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name='collection_routes',
        help_text='Primary waste type collected on this route',
    )
    estimated_tonnes_collected = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        null=True,
        blank=True,
        help_text='Estimated tonnes collected per run on this route',
    )
    description = models.TextField(blank=True)
    wards_covered = models.ManyToManyField('geography.Ward', blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class CollectionRouteImage(TimeStampedModel):
    route = models.ForeignKey(
        CollectionRoute,
        on_delete=models.CASCADE,
        related_name='images',
    )
    image = models.ImageField(upload_to='collection-routes/%Y/%m/')
    caption = models.CharField(max_length=255, blank=True)
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.route.code} image #{self.pk}'


class CollectionSchedule(TimeStampedModel):
    route = models.ForeignKey(
        CollectionRoute,
        on_delete=models.CASCADE,
        related_name='schedules',
    )
    day_of_week = models.PositiveSmallIntegerField(help_text='0=Monday, 6=Sunday')
    start_time = models.TimeField(null=True, blank=True)
    frequency = models.CharField(max_length=50, default='weekly')

    def __str__(self):
        return f'{self.route.name} - day {self.day_of_week}'


class CollectionRecord(TimeStampedModel):
    route = models.ForeignKey(
        CollectionRoute,
        on_delete=models.PROTECT,
        related_name='collection_records',
    )
    contractor = models.ForeignKey(
        Contractor,
        on_delete=models.PROTECT,
        related_name='collection_records',
    )
    vehicle = models.ForeignKey(
        Vehicle,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )
    collection_date = models.DateField()
    waste_collected_tonnes = models.DecimalField(max_digits=12, decimal_places=3)
    households_served = models.PositiveIntegerField(null=True, blank=True)
    notes = models.TextField(blank=True)
    recorded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
    )

    class Meta:
        ordering = ['-collection_date']

    def __str__(self):
        return f'{self.route.code} - {self.collection_date}'


class LandfillDeliveryRecord(TimeStampedModel):
    collection_record = models.ForeignKey(
        CollectionRecord,
        on_delete=models.CASCADE,
        related_name='landfill_deliveries',
        null=True,
        blank=True,
    )
    contractor = models.ForeignKey(
        Contractor,
        on_delete=models.PROTECT,
        related_name='landfill_deliveries',
    )
    disposal_site = models.ForeignKey(
        'geography.DisposalSite',
        on_delete=models.PROTECT,
        related_name='deliveries',
    )
    delivery_date = models.DateField()
    quantity_tonnes = models.DecimalField(max_digits=12, decimal_places=3)
    vehicle = models.ForeignKey(Vehicle, on_delete=models.SET_NULL, null=True, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['-delivery_date']

    def __str__(self):
        return f'{self.disposal_site.name} - {self.delivery_date}'
