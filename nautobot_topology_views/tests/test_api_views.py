"""Regression tests for the API-view port fixes (PR #6).

save_coords: Nautobot pks are UUIDs, and a bad id must 400 (filter().first())
instead of 500 (.get()). XML export: an empty diagram returns '' (str), which
the old unconditional .decode() crashed on.
"""

from django.test import override_settings
from nautobot.core.testing import TestCase
from nautobot.dcim.models import Device
from nautobot.users.models import User
from rest_framework.test import APIRequestFactory, force_authenticate

from nautobot_topology_views.api.views import ExportTopoToXML, SaveCoordsViewSet
from nautobot_topology_views.tests._common import TopologyFixtureMixin

_PLUGINS_CONFIG = {
    "nautobot_topology_views": {
        "static_image_directory": "nautobot_topology_views/img",
        "allow_coordinates_saving": True,
        "always_save_coordinates": False,
    }
}


@override_settings(PLUGINS_CONFIG=_PLUGINS_CONFIG)
class SaveCoordsTest(TopologyFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_superuser(username="coord-admin")
        cls.location = cls.make_location()
        cls.role = cls.make_role()
        cls.device = cls.make_device(cls.location, cls.role, name="sw1")

    def _patch(self, node_id):
        factory = APIRequestFactory()
        view = SaveCoordsViewSet.as_view({"patch": "save_coords"})
        request = factory.patch(
            "/", {"node_id": node_id, "x": 10, "y": 20, "group": "default"}, format="json"
        )
        force_authenticate(request, user=self.admin)
        return view(request)

    def test_device_uuid_routes_to_device(self):
        # A bare UUID must be treated as a device even if it starts with c/p/f.
        response = self._patch(str(self.device.pk))
        self.assertEqual(response.status_code, 200)

    def test_bad_node_id_returns_400_not_500(self):
        # Old code used .get() -> uncaught DoesNotExist (500). Now filter().first().
        response = self._patch("f00ff00f-dead-beef-0000-000000000000")
        self.assertEqual(response.status_code, 400)


class XMLExportTest(TopologyFixtureMixin, TestCase):
    def test_empty_result_does_not_crash(self):
        # No devices -> get_topology_data returns None -> export returns '' (str);
        # the old .decode() crashed on that. request.GET must be non-empty.
        admin = User.objects.create_superuser(username="xml-admin")
        factory = APIRequestFactory()
        view = ExportTopoToXML.as_view({"get": "list"})
        request = factory.get("/?show_cables=True")
        force_authenticate(request, user=admin)
        response = view(request)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Device.objects.count(), 0)
