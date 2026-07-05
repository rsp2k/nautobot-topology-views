"""Shared fixture helpers for the topology-views regression suite.

Every builder is verified against Nautobot 3.1.6. Statuses are seeded by
migrations; LocationTypes and Device Roles are not, so we create them.
"""

from django.contrib.contenttypes.models import ContentType
from nautobot.circuits.models import (
    Circuit,
    CircuitTermination,
    CircuitType,
    Provider,
    ProviderNetwork,
)
from nautobot.dcim.models import (
    Cable,
    Device,
    DeviceType,
    Interface,
    Location,
    LocationType,
    Manufacturer,
    Module,
    ModuleBay,
    ModuleType,
    PowerFeed,
    PowerPanel,
)
from nautobot.extras.models import Role, Status
from nautobot.users.models import User

from nautobot_topology_views.models import IndividualOptions
from nautobot_topology_views.views import get_topology_data


def _status(model, name="Active"):
    return Status.objects.get_for_model(model).get(name=name)


# All of get_topology_data's 22 positional args, with inert defaults so a test
# only sets the one or two toggles it exercises.
_TOPO_DEFAULTS = {
    "show_unconnected": False,
    "ignore_cable_type": [],
    "save_coords": False,
    "show_cables": False,
    "show_circuit": False,
    "show_logical_connections": False,
    "show_single_cable_logical_conns": False,
    "show_neighbors": False,
    "show_power": False,
    "show_wireless": False,
    "group_sites": False,
    "group_locations": False,
    "group_racks": False,
    "group_virtualchassis": False,
    "group_id": "default",
    "straight_cables": False,
    "draw_termination_labels": False,
    "draw_cable_labels": False,
    "grid_size": [50, 50],
    "node_label_items": [],
}


def run_topology(queryset, individual_options, **overrides):
    """Call get_topology_data with inert defaults plus the given toggles."""
    kwargs = _TOPO_DEFAULTS.copy()
    kwargs.update(overrides)
    return get_topology_data(queryset=queryset, individualOptions=individual_options, **kwargs)


class TopologyFixtureMixin:
    """Factory helpers usable from setUpTestData / setUp."""

    @classmethod
    def make_location(cls):
        lt = LocationType.objects.create(name="TestSite")
        lt.content_types.set(
            ContentType.objects.get_for_models(
                Device, PowerPanel, PowerFeed, CircuitTermination
            ).values()
        )
        return Location.objects.create(
            name="Loc1", location_type=lt, status=_status(Location)
        )

    @classmethod
    def make_individual_options(cls):
        user = User.objects.create(username="topo-tester")
        return IndividualOptions.objects.create(user=user)

    @classmethod
    def make_role(cls):
        role = Role.objects.create(name="switch")
        role.content_types.add(ContentType.objects.get_for_model(Device))
        return role

    @classmethod
    def make_device(cls, location, role, name="dev1"):
        mfr = Manufacturer.objects.create(name=f"Mfr-{name}")
        dt = DeviceType.objects.create(manufacturer=mfr, model=f"Model-{name}")
        return Device.objects.create(
            name=name,
            device_type=dt,
            role=role,
            location=location,
            status=_status(Device),
        )

    @classmethod
    def make_interface(cls, device=None, module=None, name="eth0", mac=None):
        return Interface.objects.create(
            device=device,
            module=module,
            name=name,
            type="1000base-t",
            status=_status(Interface),
            mac_address=mac,
        )

    @classmethod
    def make_cable(cls, term_a, term_b):
        return Cable.objects.create(
            termination_a=term_a, termination_b=term_b, status=_status(Cable, "Connected")
        )

    # --- circuits -------------------------------------------------------
    @classmethod
    def make_circuit(cls):
        provider = Provider.objects.create(name="Prov1")
        ctype = CircuitType.objects.create(name="Transit")
        return Circuit.objects.create(
            cid="circ1", provider=provider, circuit_type=ctype, status=_status(Circuit)
        )

    @classmethod
    def make_circuit_termination(cls, circuit, location=None, provider_network=None, side="A"):
        return CircuitTermination.objects.create(
            circuit=circuit, term_side=side, location=location, provider_network=provider_network
        )

    @classmethod
    def make_provider_network(cls, provider):
        return ProviderNetwork.objects.create(name="PN1", provider=provider)

    # --- modules (device=None terminations) -----------------------------
    @classmethod
    def make_module_interface(cls, parent_device, name="mod-eth0"):
        mfr = parent_device.device_type.manufacturer
        mtype = ModuleType.objects.create(manufacturer=mfr, model="MT1")
        bay = ModuleBay.objects.create(parent_device=parent_device, name="Bay0", position="0")
        module = Module.objects.create(
            module_type=mtype, parent_module_bay=bay, status=_status(Module)
        )
        return cls.make_interface(device=None, module=module, name=name)
