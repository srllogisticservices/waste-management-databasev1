from django.contrib import admin

from audit.models import AuditLog, BackupRecord, DataChangeHistory


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'user', 'action', 'model_name', 'object_repr', 'ip_address')
    list_filter = ('action', 'model_name', 'created_at')
    search_fields = ('object_repr', 'model_name', 'user__username')
    readonly_fields = (
        'user', 'action', 'model_name', 'object_id', 'object_repr',
        'changes', 'ip_address', 'created_at', 'updated_at',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(DataChangeHistory)
class DataChangeHistoryAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'changed_by', 'model_name', 'object_id', 'field_name')
    list_filter = ('model_name', 'field_name', 'created_at')
    search_fields = ('model_name', 'object_id', 'field_name', 'changed_by__username')
    readonly_fields = (
        'model_name', 'object_id', 'field_name', 'old_value', 'new_value',
        'changed_by', 'created_at', 'updated_at',
    )

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return request.user.is_superuser


@admin.register(BackupRecord)
class BackupRecordAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'backup_type', 'status', 'file_path', 'file_size_bytes')
    list_filter = ('backup_type', 'status', 'created_at')
    readonly_fields = ('created_at', 'updated_at')
