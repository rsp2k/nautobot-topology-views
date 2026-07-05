"""Regression tests for the Circuit/PowerFeed cable-model port fixes (PR #9).

These exercise the code paths that 500'd against real data: single-GFK cable
terminations, provider_network, the PowerFeed cable-end dead code, and the
Circuit node's circuit_type.
"""

from nautobot.core.testing import TestCase
from nautobot.dcim.models import Device, PowerFeed, PowerPanel, PowerPort

from nautobot_topology_views.tests._common import TopologyFixtureMixin, _status, run_topology
from nautobot_topology_views.views import create_node


class TopologyDataTest(TopologyFixtureMixin, TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.opts = cls.make_individual_options()
        cls.location = cls.make_location()
        cls.role = cls.make_role()
        cls.device = cls.make_device(cls.location, cls.role, name="sw1")
        cls.iface = cls.make_interface(device=cls.device, name="eth0")

    def test_circuit_cabled_termination_renders(self):
        # Old code indexed cable.a_terminations[0] (list); Nautobot's Cable has
        # single GFKs termination_a/termination_b -> AttributeError before the fix.
        circuit = self.make_circuit()
        ct = self.make_circuit_termination(circuit, location=self.location, side="A")
        self.make_cable(self.iface, ct)
        result = run_topology(Device.objects.all(), self.opts, show_circuit=True)
        self.assertIsNotNone(result)

    def test_provider_network_termination(self):
        # Old code read circuit_termination.termination; the field is
        # provider_network on Nautobot's CircuitTermination.
        circuit = self.make_circuit()
        pn = self.make_provider_network(circuit.provider)
        self.make_circuit_termination(circuit, provider_network=pn, side="Z")
        result = run_topology(Device.objects.all(), self.opts, show_circuit=True)
        self.assertIsNotNone(result)

    def test_powerfeed_render(self):
        # Old code wrote cable_ids[...][power_feed.cable_end]; PowerFeed has no
        # cable_end field -> AttributeError once a feed was cabled.
        panel = PowerPanel.objects.create(name="panel1", location=self.location)
        feed = PowerFeed.objects.create(
            name="feed1", power_panel=panel, status=_status(PowerFeed)
        )
        pp = PowerPort.objects.create(device=self.device, name="psu0")
        self.make_cable(pp, feed)
        result = run_topology(Device.objects.all(), self.opts, show_power=True)
        self.assertIsNotNone(result)

    def test_create_node_circuit_uses_circuit_type(self):
        # Old code read circuit.type (does not exist); the field is circuit_type.
        circuit = self.make_circuit()
        node = create_node(circuit, False, [])
        self.assertEqual(node["id"], f"c{circuit.pk}")
        self.assertIn(circuit.circuit_type.name, str(node))
