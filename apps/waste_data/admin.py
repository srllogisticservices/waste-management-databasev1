from django.contrib import admin
from import_export.admin import ImportExportModelAdmin

from waste_data.models import PendingCsvImport, WasteRecord, WasteType


@admin.register(WasteType)
class WasteTypeAdmin(admin.ModelAdmin):
    list_display = ('code', 'name', 'category', 'is_hazardous', 'is_active')
    list_filter = ('category', 'is_hazardous', 'is_active')
    search_fields = ('name', 'code')
    readonly_fields = ('code',)

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ('code',)
        return ()


@admin.register(PendingCsvImport)
class PendingCsvImportAdmin(admin.ModelAdmin):
    list_display = (
        'original_filename', 'module', 'status', 'row_count',
        'records_imported', 'records_updated', 'approved_by', 'imported_at',
        'uploaded_by', 'created_at',
    )
    list_filter = ('status', 'module')
    readonly_fields = (
        'uploaded_file', 'uploaded_by', 'missing_columns', 'validation_errors',
        'review_summary', 'import_result', 'reviewed_by', 'reviewed_at',
        'approved_by', 'approved_at', 'imported_by', 'imported_at',
        'records_imported', 'records_updated', 'records_skipped', 'records_failed',
    )


@admin.register(WasteRecord)
class WasteRecordAdmin(ImportExportModelAdmin):
    list_display = (
        'reference_number', 'waste_type', 'quantity', 'province',
        'collection_date', 'is_deleted',
    )
    list_filter = ('province', 'waste_type', 'disposal_method')
    readonly_fields = ('reference_number',)

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ('reference_number',)
        return ()
