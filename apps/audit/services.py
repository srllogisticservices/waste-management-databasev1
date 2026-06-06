"""Audit trail helpers — record user actions for administrator review."""

from __future__ import annotations

SKIP_AUDIT_MODELS = frozenset({
    'AuditLog',
    'UserActivityLog',
    'DataChangeHistory',
})

SENSITIVE_FIELDS = frozenset({
    'password',
    'last_login',
})


def get_client_ip(request) -> str | None:
    return getattr(request, 'audit_ip', None)


def get_model_label(instance) -> str:
    return instance._meta.label.split('.')[-1]


def should_audit_instance(instance) -> bool:
    return get_model_label(instance) not in SKIP_AUDIT_MODELS


def _field_value(instance, field_name: str) -> str:
    val = getattr(instance, field_name, None)
    if val is None:
        return ''
    if hasattr(val, 'pk'):
        return str(val.pk)
    return str(val)


def snapshot_instance(instance) -> dict[str, str]:
    data = {}
    for field in instance._meta.fields:
        if field.name in SENSITIVE_FIELDS or field.primary_key:
            continue
        data[field.name] = _field_value(instance, field.name)
    return data


def diff_snapshots(before: dict[str, str], after: dict[str, str]) -> dict[str, dict[str, str]]:
    changes = {}
    for key in set(before) | set(after):
        old = before.get(key, '')
        new = after.get(key, '')
        if old != new:
            changes[key] = {'old': old, 'new': new}
    return changes


def record_audit(
    request,
    action: str,
    instance=None,
    *,
    model_name: str = '',
    object_id: str = '',
    object_repr: str = '',
    changes: dict | None = None,
):
    from audit.models import AuditLog

    user = request.user if getattr(request, 'user', None) and request.user.is_authenticated else None
    if instance is not None:
        model_name = model_name or get_model_label(instance)
        object_id = str(getattr(instance, 'pk', '') or '')
        object_repr = (object_repr or str(instance))[:255]

    AuditLog.objects.create(
        user=user,
        action=action,
        model_name=model_name,
        object_id=object_id,
        object_repr=object_repr,
        changes=changes or {},
        ip_address=get_client_ip(request),
    )


def record_field_changes(request, instance, changes: dict):
    from audit.models import DataChangeHistory

    if not changes or not should_audit_instance(instance):
        return

    user = request.user if getattr(request, 'user', None) and request.user.is_authenticated else None
    model_name = get_model_label(instance)
    object_id = str(instance.pk)
    rows = [
        DataChangeHistory(
            model_name=model_name,
            object_id=object_id,
            field_name=field,
            old_value=str(vals.get('old', ''))[:2000],
            new_value=str(vals.get('new', ''))[:2000],
            changed_by=user,
        )
        for field, vals in changes.items()
    ]
    DataChangeHistory.objects.bulk_create(rows)


def log_model_create(request, instance):
    from audit.models import AuditLog

    if not should_audit_instance(instance):
        return
    record_audit(request, AuditLog.ActionType.CREATE, instance)


def log_model_update(request, instance, before: dict[str, str] | None = None):
    from audit.models import AuditLog

    if not should_audit_instance(instance):
        return
    before = before or {}
    after = snapshot_instance(instance)
    changes = diff_snapshots(before, after)
    record_audit(
        request,
        AuditLog.ActionType.UPDATE,
        instance,
        changes=changes,
    )
    record_field_changes(request, instance, changes)


def log_model_delete(request, instance):
    from audit.models import AuditLog

    if not should_audit_instance(instance):
        return
    record_audit(request, AuditLog.ActionType.DELETE, instance)


def record_activity(
    request,
    action: str,
    *,
    resource_type: str = '',
    resource_id: str = '',
    details: dict | None = None,
):
    from accounts.models import UserActivityLog

    user = request.user if getattr(request, 'user', None) and request.user.is_authenticated else None
    UserActivityLog.objects.create(
        user=user,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id or ''),
        ip_address=get_client_ip(request),
        user_agent=(request.META.get('HTTP_USER_AGENT') or '')[:500],
        details=details or {},
    )
