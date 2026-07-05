"""Regression tests for the permission-string port fixes (PR #7).

Nautobot removed Site (Location replaces it) and moved Role to extras. A
permission codename that no longer exists silently denies access, so the fix
is verified by proving the new codenames resolve and the old ones do not.
"""

from django.contrib.auth.models import Permission
from nautobot.core.testing import TestCase

from nautobot_topology_views.api.views import SaveRoleImageViewSet
from nautobot_topology_views.views import TopologyImagesView


def _perm_exists(dotted):
    app_label, codename = dotted.split(".", 1)
    return Permission.objects.filter(
        content_type__app_label=app_label, codename=codename
    ).exists()


class PermissionStringTest(TestCase):
    def test_new_codenames_resolve(self):
        for dotted in (
            "dcim.view_location",
            "extras.view_role",
            "extras.add_role",
            "extras.change_role",
        ):
            self.assertTrue(_perm_exists(dotted), f"{dotted} should exist on Nautobot 3.x")

    def test_old_codenames_are_gone(self):
        for dotted in ("dcim.view_site", "dcim.view_role", "dcim.add_role", "dcim.change_role"):
            self.assertFalse(_perm_exists(dotted), f"{dotted} should not exist on Nautobot 3.x")

    def test_view_permission_tuples_only_reference_real_perms(self):
        # Every codename the views require must be a grantable permission.
        for dotted in TopologyImagesView.permission_required:
            self.assertTrue(_perm_exists(dotted), f"TopologyImagesView requires missing {dotted}")
        for dotted in SaveRoleImageViewSet.permission_required:
            self.assertTrue(_perm_exists(dotted), f"SaveRoleImageViewSet requires missing {dotted}")
