"""Role capability matrix and portal route access for ECD WMDB."""

from accounts.models import Role

# Frontend hash routes (without #/)
ALL_STAFF_ROUTES = frozenset({
    'dashboard',
    'users',
    'roles',
    'audit-logs',
    'activity-logs',
    'change-history',
    'system-modules',
    'application-layer',
    'database-management',
    'database-domains',
    'import',
    'provinces',
    'municipalities',
    'wards',
    'zones',
    'communities',
    'disposal-sites',
    'maps',
    'waste-types',
    'waste-records',
    'collection-records',
    'collection-routes',
    'landfill-deliveries',
    'vehicles',
    'projects',
    'contractors',
    'complaints',
    'enquiries',
    'permits',
    'illegal-dumping',
    'resources',
    'public-complaint',
    'waste-trends',
    'reports-export',
})

ADMIN_ROUTES = frozenset({
    'users',
    'roles',
    'audit-logs',
    'activity-logs',
    'change-history',
})

ROLE_DESCRIPTIONS = {
    Role.Code.SYSTEM_ADMIN: 'Full system access',
    Role.Code.ECD_OFFICER: 'National-level management, approval, reporting',
    Role.Code.PROVINCIAL_OFFICER: 'Province-level data entry, updates, reports',
    Role.Code.MUNICIPAL_OFFICER: 'Municipality-level waste records and reports',
    Role.Code.CONTRACTOR: 'Submit collection, disposal, vehicle, and invoice records',
    Role.Code.DATA_ENTRY: 'Enter and update assigned records only',
    Role.Code.STAKEHOLDER: 'View selected reports, submit project/activity data',
    Role.Code.PUBLIC: 'Submit complaints/enquiries only',
}


def _role(user):
    return getattr(user, 'role', None)


def routes_for_role(role) -> set[str]:
    """Return portal routes a role may open."""
    if not role:
        return {'dashboard'}

    code = role.code

    if code == Role.Code.PUBLIC:
        return {'dashboard', 'public-complaint'}

    if code == Role.Code.CONTRACTOR:
        return {
            'dashboard',
            'collection-routes',
            'collection-records',
            'landfill-deliveries',
            'vehicles',
        }

    if code == Role.Code.STAKEHOLDER:
        return {
            'dashboard',
            'projects',
            'maps',
            'public-complaint',
        }

    if code == Role.Code.DATA_ENTRY:
        return {
            'dashboard',
            'waste-types',
            'waste-records',
            'maps',
        }

    routes = {'dashboard', 'maps', 'public-complaint'}

    if role.can_manage_users:
        routes |= ADMIN_ROUTES | {'database-management'}

    if role.can_import_data:
        routes.add('import')

    if role.can_manage_waste_data:
        routes |= {
            'waste-types',
            'waste-records',
            'collection-records',
            'collection-routes',
            'landfill-deliveries',
            'disposal-sites',
            'vehicles',
        }

    if role.can_manage_projects:
        routes |= {'projects', 'contractors'}

    if role.can_manage_complaints:
        routes |= {'complaints', 'enquiries'}

    if role.can_manage_permits:
        routes.add('permits')

    if role.can_manage_enforcement:
        routes.add('illegal-dumping')

    if role.can_view_reports:
        routes |= {'resources', 'waste-trends'}

    if role.can_export_data:
        routes.add('reports-export')

    if code in (Role.Code.SYSTEM_ADMIN, Role.Code.ECD_OFFICER):
        routes |= {
            'system-modules',
            'application-layer',
            'database-management',
            'database-domains',
            'provinces',
            'municipalities',
            'wards',
            'zones',
            'communities',
        }

    if code == Role.Code.PROVINCIAL_OFFICER:
        routes |= {
            'provinces',
            'municipalities',
            'wards',
            'zones',
            'communities',
            'disposal-sites',
            'projects',
            'complaints',
            'enquiries',
        }

    if code == Role.Code.MUNICIPAL_OFFICER:
        routes |= {
            'municipalities',
            'wards',
            'zones',
            'communities',
            'disposal-sites',
            'complaints',
        }

    return routes & ALL_STAFF_ROUTES


def build_user_permissions(user) -> dict:
    """Capability payload exposed on /api/users/me/ for the portal."""
    from accounts.permissions import user_can_delete_data, user_is_system_admin

    role = _role(user)
    is_admin = user_is_system_admin(user)

    caps = {
        'is_system_admin': is_admin,
        'role_description': ROLE_DESCRIPTIONS.get(role.code, '') if role else '',
        'can_manage_users': bool(is_admin or (role and role.can_manage_users)),
        'can_manage_waste_data': bool(is_admin or (role and role.can_manage_waste_data)),
        'can_manage_projects': bool(is_admin or (role and role.can_manage_projects)),
        'can_manage_complaints': bool(is_admin or (role and role.can_manage_complaints)),
        'can_manage_permits': bool(is_admin or (role and role.can_manage_permits)),
        'can_manage_enforcement': bool(is_admin or (role and role.can_manage_enforcement)),
        'can_view_reports': bool(is_admin or (role and role.can_view_reports)),
        'can_export_data': bool(is_admin or (role and role.can_export_data)),
        'can_import_data': bool(is_admin or (role and role.can_import_data)),
        'can_approve_data': bool(
            is_admin or (role and role.code == Role.Code.ECD_OFFICER)
        ),
        'can_submit_contractor_records': bool(
            is_admin
            or (role and role.code == Role.Code.CONTRACTOR)
            or (role and role.can_manage_waste_data and role.code != Role.Code.DATA_ENTRY)
        ),
        'can_access_staff_portal': bool(
            user.is_authenticated
            and role
            and role.code != Role.Code.PUBLIC
        ),
        'can_delete_data': user_can_delete_data(user),
        'allowed_routes': sorted(routes_for_role(role)) if role else ['dashboard'],
    }

    if is_admin:
        caps['allowed_routes'] = sorted(ALL_STAFF_ROUTES)

    return caps
