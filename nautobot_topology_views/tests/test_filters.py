"""Regression tests for DeviceFilterSet port fixes (PR #5).

Each targets a NetBox-ism that raises or silently no-ops on Nautobot 3.x:
status as StatusField FK, single-field mac_address, manufacturer by name,
and the removed oob_ip filter.
"""

from nautobot.core.testing import TestCase
from nautobot.dcim.models import Device
from nautobot.extras.models import Status

from nautobot_topology_views.filters import DeviceFilterSet
from nautobot_topology_views.tests._common import TopologyFixtureMixin


class DeviceFilterSetTest(TopologyFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.location = cls.make_location()
        cls.role = cls.make_role()
        cls.active = cls.make_device(cls.location, cls.role, name="active-dev")
        cls.make_interface(device=cls.active, name="eth0", mac="00:11:22:33:44:55")

        cls.offline = cls.make_device(cls.location, cls.role, name="offline-dev")
        cls.offline.status = Status.objects.get_for_model(Device).get(name="Offline")
        cls.offline.save()

    def _qs(self, data):
        return DeviceFilterSet(data=data, queryset=Device.objects.all()).qs

    def test_status_filter_by_name(self):
        # Old code used MultipleChoiceFilter(DeviceStatusChoices); Device.status is
        # a StatusField FK, so a raw choice string raised ValidationError.
        qs = self._qs({"status": ["Active"]})
        self.assertIn(self.active, qs)
        self.assertNotIn(self.offline, qs)

    def test_mac_address_filter(self):
        # Old path interfaces__mac_addresses__mac_address FieldErrors; the field
        # is interfaces__mac_address on Nautobot.
        qs = self._qs({"mac_address": ["00:11:22:33:44:55"]})
        self.assertEqual(list(qs), [self.active])

    def test_manufacturer_filter_by_name(self):
        # Nautobot 3 has no slug; the filter resolves by manufacturer name.
        qs = self._qs({"manufacturer": ["Mfr-active-dev"]})
        self.assertEqual(list(qs), [self.active])

    def test_oob_ip_filter_removed(self):
        # core Device has no oob_ip field; the has_oob_ip filter was removed.
        self.assertNotIn("has_oob_ip", DeviceFilterSet().filters)
