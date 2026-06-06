from django.contrib import admin

from core.models import (
    ApplicationModule,
    DatabaseStorageDomain,
    KeySystemModule,
    SystemLayer,
    SystemModuleLink,
)


class SystemModuleLinkInline(admin.TabularInline):
    model = SystemModuleLink
    extra = 0
    fields = ('label', 'route', 'api_path', 'sort_order', 'is_active')


@admin.register(KeySystemModule)
class KeySystemModuleAdmin(admin.ModelAdmin):
    list_display = ('number', 'name', 'code', 'is_active')
    inlines = [SystemModuleLinkInline]
    ordering = ('number',)


class ApplicationModuleInline(admin.TabularInline):
    model = ApplicationModule
    extra = 0
    fields = ('code', 'name', 'sort_order', 'is_active', 'frontend_route')


class DatabaseStorageDomainInline(admin.TabularInline):
    model = DatabaseStorageDomain
    extra = 0
    fields = ('code', 'name', 'django_apps', 'frontend_route', 'sort_order', 'is_active')


@admin.register(SystemLayer)
class SystemLayerAdmin(admin.ModelAdmin):
    list_display = ('section_number', 'title', 'code', 'is_active')
    inlines = [ApplicationModuleInline, DatabaseStorageDomainInline]


@admin.register(DatabaseStorageDomain)
class DatabaseStorageDomainAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'layer', 'django_apps', 'sort_order', 'is_active')
    list_filter = ('layer', 'is_active')
    search_fields = ('name', 'code', 'stores', 'example_models')


@admin.register(ApplicationModule)
class ApplicationModuleAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'layer', 'django_app', 'sort_order', 'is_active')
    list_filter = ('layer', 'is_active')
    search_fields = ('name', 'code', 'description')
