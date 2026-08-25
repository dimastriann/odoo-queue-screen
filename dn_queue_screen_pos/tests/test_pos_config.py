"""Tests for Point of Sale queue configuration."""

from odoo.exceptions import UserError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestPosQueueConfiguration(TransactionCase):
    """Verify installation, roles, and company-safe POS configuration."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.channel = cls.env["queue.screen.channel"].create(
            {"name": "POS Collection"},
        )
        cls.pos_config = cls.env["pos.config"].create(
            {"name": "Queue POS"},
        )

    def test_module_fields_and_roles_are_installed(self):
        self.assertIn("queue_screen_enabled", self.pos_config._fields)
        self.assertIn("queue_channel_id", self.pos_config._fields)

        operator_group = self.env.ref(
            "dn_queue_screen_pos.group_queue_screen_pos_operator",
        )
        manager_group = self.env.ref(
            "dn_queue_screen_pos.group_queue_screen_pos_manager",
        )
        self.assertIn(
            self.env.ref("dn_queue_screen.group_queue_screen_operator"),
            operator_group.implied_ids,
        )
        self.assertIn(
            self.env.ref("point_of_sale.group_pos_user"),
            operator_group.implied_ids,
        )
        self.assertIn(operator_group, manager_group.implied_ids)
        self.assertIn(
            self.env.ref("dn_queue_screen.group_queue_screen_manager"),
            manager_group.implied_ids,
        )
        self.assertIn(
            self.env.ref("point_of_sale.group_pos_manager"),
            manager_group.implied_ids,
        )
        self.assertIn(self.env.ref("base.user_admin"), manager_group.user_ids)

    def test_enable_queue_requires_channel(self):
        with self.assertRaises(ValidationError):
            self.pos_config.queue_screen_enabled = True

    def test_queue_can_be_enabled_for_same_company_channel(self):
        self.pos_config.write(
            {
                "queue_screen_enabled": True,
                "queue_channel_id": self.channel.id,
            },
        )

        self.assertTrue(self.pos_config.queue_screen_enabled)
        self.assertEqual(self.pos_config.queue_channel_id, self.channel)

    def test_queue_configuration_is_saved_from_pos_settings(self):
        settings = self.env["res.config.settings"].create(
            {
                "pos_config_id": self.pos_config.id,
                "pos_queue_screen_enabled": True,
                "pos_queue_channel_id": self.channel.id,
            },
        )

        self.assertTrue(settings.pos_queue_screen_enabled)
        self.assertEqual(settings.pos_queue_channel_id, self.channel)
        self.assertTrue(self.pos_config.queue_screen_enabled)
        self.assertEqual(self.pos_config.queue_channel_id, self.channel)

    def test_queue_channel_must_match_pos_company(self):
        other_company = self.env["res.company"].create({"name": "Other POS Company"})
        self.env.user.company_ids = [(4, other_company.id)]
        other_channel = self.env["queue.screen.channel"].with_company(
            other_company,
        ).create(
            {
                "name": "Other Company POS Queue",
                "company_id": other_company.id,
            },
        )

        with self.assertRaises(UserError):
            self.pos_config.queue_channel_id = other_channel
