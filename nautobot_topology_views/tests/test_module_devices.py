"""Regression tests for module-hosted terminations and the location filter.

Covers PR #8 (Module has no device FK -> reach it via the module bay) and the
module-terminations helper it builds on (device may be None).
"""

from nautobot.core.testing import TestCase
from nautobot.dcim.models import Device

from nautobot_topology_views.tests._common import TopologyFixtureMixin, run_topology
from nautobot_topology_views.views import get_termination_device, get_topology_data


class ModuleDeviceTest(TopologyFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.opts = cls.make_individual_options()
        cls.location = cls.make_location()
        cls.role = cls.make_role()
        cls.sw1 = cls.make_device(cls.location, cls.role, name="sw1")
        cls.sw2 = cls.make_device(cls.location, cls.role, name="sw2")
        # A module-hosted interface on sw1 (its own .device is None).
        cls.mod_iface = cls.make_module_interface(cls.sw1, name="mod-eth0")
        cls.peer_iface = cls.make_interface(device=cls.sw2, name="eth0")
        cls.make_cable(cls.mod_iface, cls.peer_iface)

    def test_module_interface_device_is_none(self):
        # Precondition for the whole bug class: the attribute exists but is None.
        self.mod_iface.refresh_from_db()
        self.assertIsNone(self.mod_iface.device)

    def test_get_termination_device_falls_back_to_module(self):
        # #4's helper: reach the parent device through the module.
        self.assertEqual(get_termination_device(self.mod_iface), self.sw1)

    def test_neighbors_query_does_not_fielderror(self):
        # Old code used device_id__in; on Nautobot the attname raises FieldError.
        result = run_topology(
            Device.objects.filter(location=self.location), self.opts, show_neighbors=True
        )
        self.assertIsNotNone(result)

    def test_logical_connections_module_bay_join(self):
        # Old code joined module__device_id__in (rejected); the fix reaches the
        # device via module__parent_module_bay__parent_device__in.
        result = run_topology(
            Device.objects.filter(location=self.location),
            self.opts,
            show_logical_connections=True,
        )
        self.assertIsNotNone(result)
