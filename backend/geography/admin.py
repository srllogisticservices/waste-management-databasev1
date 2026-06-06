from django.contrib import admin
from import_export.admin import ImportExportModelAdmin

from geography.models import Community, DisposalSite, Municipality, Province, Ward, Zone


@admin.register(Province)
class ProvinceAdmin(ImportExportModelAdmin):
    list_display = ('code', 'name', 'population', 'area_km2', 'is_active')
    search_fields = ('name', 'code')
    readonly_fields = ('code',)

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ('code',)
        return ()


@admin.register(Municipality)
class MunicipalityAdmin(ImportExportModelAdmin):
    list_display = ('name', 'code', 'province', 'is_active')
    list_filter = ('province',)


@admin.register(Ward)
class WardAdmin(ImportExportModelAdmin):
    list_display = ('code', 'name', 'municipality', 'is_active')
    list_filter = ('municipality',)
    readonly_fields = ('code',)

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ('code',)
        return ()


@admin.register(Zone)
class ZoneAdmin(admin.ModelAdmin):
    list_display = ('name', 'ward')


@admin.register(Community)
class CommunityAdmin(admin.ModelAdmin):
    list_display = ('name', 'ward', 'zone')


@admin.register(DisposalSite)
class DisposalSiteAdmin(admin.ModelAdmin):
    list_display = ('name', 'site_type', 'province', 'is_operational')
    list_filter = ('site_type', 'province')
