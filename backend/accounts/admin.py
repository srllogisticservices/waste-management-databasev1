from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from accounts.models import Role, User, UserActivityLog


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_active')
    list_filter = ('code', 'is_active')


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'role', 'province', 'is_account_active', 'is_active')
    list_filter = ('role', 'province', 'is_account_active', 'is_staff')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('ECD Profile', {
            'fields': (
                'role', 'phone', 'organization', 'job_title',
                'province', 'municipality', 'is_account_active', 'notes',
            ),
        }),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('ECD Profile', {'fields': ('role', 'phone', 'organization')}),
    )


@admin.register(UserActivityLog)
class UserActivityLogAdmin(admin.ModelAdmin):
    list_display = ('user', 'action', 'resource_type', 'created_at')
    readonly_fields = ('created_at', 'updated_at')
