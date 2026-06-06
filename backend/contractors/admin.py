from django.contrib import admin

from contractors.models import (
    CollectionRecord,
    CollectionRoute,
    CollectionRouteImage,
    Contractor,
    LandfillDeliveryRecord,
    Vehicle,
)


class CollectionRouteImageInline(admin.TabularInline):
    model = CollectionRouteImage
    extra = 0


@admin.register(CollectionRoute)
class CollectionRouteAdmin(admin.ModelAdmin):
    list_display = (
        'code', 'name', 'contractor', 'disposal_site', 'waste_type',
        'estimated_tonnes_collected', 'is_active',
    )
    list_filter = ('is_active', 'municipality', 'waste_type')
    search_fields = ('name', 'code', 'contractor__company_name')
    inlines = [CollectionRouteImageInline]


@admin.register(Contractor)
class ContractorAdmin(admin.ModelAdmin):
    list_display = ('company_name', 'registration_number', 'contact_person', 'is_active')
    search_fields = ('company_name', 'registration_number')


admin.site.register(Vehicle)
admin.site.register(CollectionRecord)
admin.site.register(LandfillDeliveryRecord)
