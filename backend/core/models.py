from django.db import models

from config.common import TimeStampedModel


class SystemLayer(TimeStampedModel):
    """Architecture layer metadata (e.g. 2.2 Application Layer)."""

    code = models.CharField(max_length=50, unique=True)
    section_number = models.CharField(max_length=20, blank=True, help_text='e.g. 2.2')
    title = models.CharField(max_length=150)
    description = models.TextField()
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['sort_order', 'title']

    def __str__(self):
        return f'{self.section_number} {self.title}'.strip()


class KeySystemModule(TimeStampedModel):
    """Primary ECD system modules (restructured navigation and scope)."""

    number = models.PositiveSmallIntegerField(unique=True, help_text='Display order 1-6')
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField()
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['sort_order', 'number']
        verbose_name = 'key system module'

    def __str__(self):
        return f'{self.number}. {self.name}'


class SystemModuleLink(TimeStampedModel):
    """Screen or feature link under a key system module."""

    key_module = models.ForeignKey(
        KeySystemModule,
        on_delete=models.CASCADE,
        related_name='links',
    )
    label = models.CharField(max_length=150)
    route = models.CharField(max_length=100, blank=True, help_text='Frontend hash route')
    api_path = models.CharField(max_length=200, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['sort_order', 'label']

    def __str__(self):
        return f'{self.key_module.code}: {self.label}'


class ApplicationModule(TimeStampedModel):
    """Core application-layer module registry for ECD WMDB."""

    layer = models.ForeignKey(
        SystemLayer,
        on_delete=models.CASCADE,
        related_name='modules',
    )
    key_system_module = models.ForeignKey(
        KeySystemModule,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='application_modules',
    )
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    responsibilities = models.TextField(
        blank=True,
        help_text='Key functions this module performs in the application layer',
    )
    django_app = models.CharField(max_length=50, blank=True)
    api_base_path = models.CharField(max_length=100, blank=True)
    frontend_route = models.CharField(
        max_length=100,
        blank=True,
        help_text='Hash route without #, e.g. waste-records or dashboard',
    )
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name


class DatabaseStorageDomain(TimeStampedModel):
    """Data domains stored in the database layer (section 2.3)."""

    layer = models.ForeignKey(
        SystemLayer,
        on_delete=models.CASCADE,
        related_name='storage_domains',
    )
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    stores = models.TextField(
        blank=True,
        help_text='Summary of record types held in this domain',
    )
    django_apps = models.CharField(
        max_length=255,
        blank=True,
        help_text='Comma-separated Django app labels',
    )
    example_models = models.CharField(
        max_length=500,
        blank=True,
        help_text='Comma-separated model names',
    )
    frontend_route = models.CharField(
        max_length=100,
        blank=True,
        help_text='UI route for managing this domain data, e.g. waste-records',
    )
    sort_order = models.PositiveSmallIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['sort_order', 'name']

    def __str__(self):
        return self.name
