from rest_framework.permissions import BasePermission, SAFE_METHODS

from accounts.models import Role

# Roles that may view and update data but must not delete records.
NO_DELETE_ROLE_CODES = frozenset({
    Role.Code.CONTRACTOR,
    Role.Code.DATA_ENTRY,
    Role.Code.ECD_OFFICER,
    Role.Code.PROVINCIAL_OFFICER,
    Role.Code.MUNICIPAL_OFFICER,
    Role.Code.STAKEHOLDER,
    Role.Code.PUBLIC,
})


def _role(user):
    return getattr(user, 'role', None)


def user_is_system_admin(user):
    """True for system administrators and Django superusers."""
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    if user.is_superuser:
        return True
    role = _role(user)
    return bool(role and role.code == Role.Code.SYSTEM_ADMIN)


def user_is_ecd_officer(user):
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    role = _role(user)
    return bool(role and role.code == Role.Code.ECD_OFFICER)


def user_is_public_only(user):
    role = _role(user)
    return bool(role and role.code == Role.Code.PUBLIC)


def user_is_contractor(user):
    role = _role(user)
    return bool(role and role.code == Role.Code.CONTRACTOR)


def user_is_stakeholder(user):
    role = _role(user)
    return bool(role and role.code == Role.Code.STAKEHOLDER)


def user_can_delete_data(user):
    """True only for roles allowed to permanently remove records."""
    if not user or not getattr(user, 'is_authenticated', False):
        return False
    if user.is_superuser:
        return True
    role = _role(user)
    if not role:
        return False
    if role.code == Role.Code.SYSTEM_ADMIN:
        return True
    if role.code in NO_DELETE_ROLE_CODES:
        return False
    return True


def user_can_approve_data(user):
    """National approval — System Administrator and ECD Officer."""
    if user_is_system_admin(user):
        return True
    return user_is_ecd_officer(user)


class IsSystemAdmin(BasePermission):
    def has_permission(self, request, view):
        return user_is_system_admin(request.user)


class DenyPublicUser(BasePermission):
    """Block Public User role from staff management modules."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return not user_is_public_only(request.user)


class IsStaffPortalUser(BasePermission):
    """Any authenticated staff role except Public User."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if user_is_system_admin(request.user):
            return True
        role = _role(request.user)
        return bool(role and role.code != Role.Code.PUBLIC)


class HasRolePermission(BasePermission):
    """Map view permission flags to role boolean fields."""

    required_flag = None

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if user_is_system_admin(request.user):
            return True
        role = _role(request.user)
        if not role or user_is_public_only(request.user):
            return request.method in SAFE_METHODS and False
        if role.code == Role.Code.SYSTEM_ADMIN:
            return True
        flag = getattr(view, 'required_role_flag', None) or self.required_flag
        if not flag:
            return True
        return getattr(role, flag, False)


class CanManageWasteData(HasRolePermission):
    required_flag = 'can_manage_waste_data'


class CanManageComplaints(HasRolePermission):
    required_flag = 'can_manage_complaints'


class CanManageProjects(HasRolePermission):
    required_flag = 'can_manage_projects'


class CanManagePermits(HasRolePermission):
    required_flag = 'can_manage_permits'


class CanManageEnforcement(HasRolePermission):
    required_flag = 'can_manage_enforcement'


class CanViewReports(HasRolePermission):
    required_flag = 'can_view_reports'


class CanExportData(HasRolePermission):
    required_flag = 'can_export_data'


class CanManageNationalData(BasePermission):
    """Geography and national configuration — admin and ECD only."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        return user_is_system_admin(request.user) or user_is_ecd_officer(request.user)


class CanWriteContractorRecords(BasePermission):
    """Contractors submit operational records; staff may manage all."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if user_is_system_admin(request.user):
            return True
        role = _role(request.user)
        if not role:
            return False
        if user_is_contractor(request.user):
            return request.method in ('POST', 'PUT', 'PATCH')
        return getattr(role, 'can_manage_waste_data', False)


class CanManageProjectsOrStakeholder(BasePermission):
    """Stakeholders submit projects; staff with project permission manage them."""

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False
        if user_is_system_admin(request.user):
            return True
        role = _role(request.user)
        if not role:
            return False
        if user_is_stakeholder(request.user):
            return request.method == 'POST'
        return getattr(role, 'can_manage_projects', False)


class CanApproveStakeholderData(BasePermission):
    """ECD Officer and System Administrator — national approval."""

    def has_permission(self, request, view):
        return user_can_approve_data(request.user)


class PublicOrAuthenticated(BasePermission):
    """Allow unauthenticated POST for public complaint/enquiry submission."""

    def has_permission(self, request, view):
        if getattr(view, 'allow_public_create', False) and request.method == 'POST':
            return True
        if not request.user.is_authenticated:
            return False
        return not user_is_public_only(request.user)
