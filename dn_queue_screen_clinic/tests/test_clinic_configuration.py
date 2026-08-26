"""Tests for clinic queue service-point configuration."""

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestClinicQueueConfiguration(TransactionCase):
    """Verify roles, configuration, and company-safe service-point access."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company = cls.env.company
        cls.channel = cls.env["queue.screen.channel"].create(
            {"name": "Clinic Registration"},
        )
        cls.service_point = cls.env["clinic.queue.service.point"].create(
            {"name": "Registration", "queue_channel_id": cls.channel.id},
        )

    def _create_user(self, name, login, group):
        return self.env["res.users"].create(
            {
                "name": name,
                "login": login,
                "company_id": self.company.id,
                "company_ids": [(6, 0, [self.company.id])],
                "group_ids": [(6, 0, [group.id])],
            },
        )

    def test_module_model_and_roles_are_installed(self):
        operator = self.env.ref(
            "dn_queue_screen_clinic.group_queue_screen_clinic_operator",
        )
        manager = self.env.ref(
            "dn_queue_screen_clinic.group_queue_screen_clinic_manager",
        )
        self.assertEqual(self.service_point.company_id, self.company)
        self.assertEqual(self.service_point.queue_channel_id, self.channel)
        self.assertIn(
            self.env.ref("dn_queue_screen.group_queue_screen_operator"),
            operator.implied_ids,
        )
        self.assertIn(operator, manager.implied_ids)
        self.assertIn(
            self.env.ref("dn_queue_screen.group_queue_screen_manager"),
            manager.implied_ids,
        )
        self.assertIn(self.env.ref("base.user_admin"), manager.user_ids)

    def test_service_point_requires_same_company_channel(self):
        other_company = self.env["res.company"].create({"name": "Other Clinic"})
        self.env.user.company_ids = [(4, other_company.id)]
        other_channel = (
            self.env["queue.screen.channel"]
            .with_company(other_company)
            .create(
                {"name": "Other Clinic Registration", "company_id": other_company.id},
            )
        )
        with self.assertRaises(ValidationError):
            self.service_point.queue_channel_id = other_channel

    def test_operator_reads_only_assigned_service_points(self):
        operator = self._create_user(
            "Clinic Operator",
            "clinic-operator",
            self.env.ref("dn_queue_screen_clinic.group_queue_screen_clinic_operator"),
        )
        self.channel.responsible_ids = [(4, operator.id)]
        hidden_channel = self.env["queue.screen.channel"].create(
            {"name": "Clinic Laboratory"},
        )
        hidden_point = self.env["clinic.queue.service.point"].create(
            {"name": "Laboratory", "queue_channel_id": hidden_channel.id},
        )
        visible = self.env["clinic.queue.service.point"].with_user(operator).search([])
        self.assertIn(self.service_point, visible)
        self.assertNotIn(hidden_point, visible)
        with self.assertRaises(AccessError):
            self.service_point.with_user(operator).write({"name": "Front Desk"})

    def test_manager_is_restricted_to_allowed_companies(self):
        other_company = self.env["res.company"].create({"name": "Remote Clinic"})
        self.env.user.company_ids = [(4, other_company.id)]
        other_channel = (
            self.env["queue.screen.channel"]
            .with_company(other_company)
            .create(
                {"name": "Remote Registration", "company_id": other_company.id},
            )
        )
        other_point = (
            self.env["clinic.queue.service.point"]
            .with_company(other_company)
            .create(
                {
                    "name": "Remote Registration",
                    "company_id": other_company.id,
                    "queue_channel_id": other_channel.id,
                },
            )
        )
        manager = self._create_user(
            "Clinic Manager",
            "clinic-manager",
            self.env.ref("dn_queue_screen_clinic.group_queue_screen_clinic_manager"),
        )
        visible = self.env["clinic.queue.service.point"].with_user(manager).search([])
        self.assertIn(self.service_point, visible)
        self.assertNotIn(other_point, visible)
