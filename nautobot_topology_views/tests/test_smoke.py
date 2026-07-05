"""Smoke test: the app is installed and the test harness runs."""

from django.apps import apps
from django.test import TestCase


class AppInstalledTest(TestCase):
    def test_app_is_installed(self):
        self.assertIn("nautobot_topology_views", [a.label for a in apps.get_app_configs()])
