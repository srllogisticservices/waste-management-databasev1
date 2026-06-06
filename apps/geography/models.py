from django.db import models

from config.common import TimeStampedModel


class Province(TimeStampedModel):
    name = models.CharField(max_length=150, unique=True)
    code = models.CharField(max_length=20, unique=True, blank=True)
    description = models.TextField(blank=True)
    population = models.PositiveIntegerField(null=True, blank=True)
    area_km2 = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.code:
            from geography.code_generators import generate_next_province_code
            self.code = generate_next_province_code()
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.code} - {self.name}' if self.code else self.name


class Municipality(TimeStampedModel):
    province = models.ForeignKey(
        Province,
        on_delete=models.CASCADE,
        related_name='municipalities',
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, blank=True)
    municipality_type = models.CharField(
        max_length=50,
        blank=True,
        help_text='e.g. city, town, rural council',
    )
    population = models.PositiveIntegerField(null=True, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        unique_together = [['province', 'code']]

    def save(self, *args, **kwargs):
        if not self.code:
            from geography.code_generators import generate_municipality_code
            self.code = generate_municipality_code()
        super().save(*args, **kwargs)

    def __str__(self):
        if self.code:
            return f'{self.code} - {self.name} ({self.province.code})'
        return f'{self.name} ({self.province.code})'


class Ward(TimeStampedModel):
    municipality = models.ForeignKey(
        Municipality,
        on_delete=models.CASCADE,
        related_name='wards',
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        unique_together = [['municipality', 'code']]

    def save(self, *args, **kwargs):
        if not self.code and self.municipality_id:
            municipality = self.municipality
            if municipality is None:
                municipality = Municipality.objects.get(pk=self.municipality_id)
            from geography.code_generators import generate_ward_code
            self.code = generate_ward_code(municipality)
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.code} - {self.name}' if self.code else self.name


class Zone(TimeStampedModel):
    ward = models.ForeignKey(
        Ward,
        on_delete=models.CASCADE,
        related_name='zones',
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class Community(TimeStampedModel):
    ward = models.ForeignKey(
        Ward,
        on_delete=models.CASCADE,
        related_name='communities',
    )
    zone = models.ForeignKey(
        Zone,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='communities',
    )
    name = models.CharField(max_length=150)
    code = models.CharField(max_length=20, blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name


class DisposalSite(TimeStampedModel):
    class SiteType(models.TextChoices):
        LANDFILL = 'landfill', 'Landfill'
        TRANSFER = 'transfer', 'Transfer Station'
        RECYCLING = 'recycling', 'Recycling Facility'
        COMPOSTING = 'composting', 'Composting Facility'
        OTHER = 'other', 'Other'

    name = models.CharField(max_length=200)
    site_type = models.CharField(max_length=30, choices=SiteType.choices)
    province = models.ForeignKey(
        Province,
        on_delete=models.CASCADE,
        related_name='disposal_sites',
    )
    municipality = models.ForeignKey(
        Municipality,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='disposal_sites',
    )
    address = models.TextField(blank=True)
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    capacity_tonnes = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    operator = models.CharField(max_length=200, blank=True)
    is_operational = models.BooleanField(default=True)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name
