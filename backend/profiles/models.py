from django.db import models

from config.common import TimeStampedModel


class ProvincialProfile(TimeStampedModel):
    province = models.OneToOneField(
        'geography.Province',
        on_delete=models.CASCADE,
        related_name='waste_profile',
    )
    waste_generation_estimate = models.TextField(blank=True)
    service_coverage_summary = models.TextField(blank=True)
    key_challenges = models.TextField(blank=True)
    priority_needs = models.TextField(blank=True)
    gaps_identified = models.TextField(blank=True)
    last_reviewed = models.DateField(null=True, blank=True)

    def __str__(self):
        return f'Provincial profile: {self.province.name}'


class MunicipalProfile(TimeStampedModel):
    municipality = models.OneToOneField(
        'geography.Municipality',
        on_delete=models.CASCADE,
        related_name='waste_profile',
    )
    waste_service_coverage = models.TextField(blank=True)
    collection_frequency = models.CharField(max_length=100, blank=True)
    population_served = models.PositiveIntegerField(null=True, blank=True)
    key_challenges = models.TextField(blank=True)
    priority_needs = models.TextField(blank=True)
    gaps_identified = models.TextField(blank=True)
    last_reviewed = models.DateField(null=True, blank=True)

    def __str__(self):
        return f'Municipal profile: {self.municipality.name}'


class WasteFacilityInfo(TimeStampedModel):
    municipal_profile = models.ForeignKey(
        MunicipalProfile,
        on_delete=models.CASCADE,
        related_name='facilities',
    )
    facility_name = models.CharField(max_length=200)
    facility_type = models.CharField(max_length=100)
    location = models.CharField(max_length=255, blank=True)
    capacity = models.CharField(max_length=100, blank=True)
    operational_status = models.CharField(max_length=50, blank=True)
    notes = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = 'waste facility info'

    def __str__(self):
        return self.facility_name
