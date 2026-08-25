"""Tests for Point of Sale queue configuration."""

from unittest.mock import patch

from psycopg2 import IntegrityError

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
        cls.pos_session = cls.env["pos.session"].create(
            {
                "name": "Queue POS Session",
                "config_id": cls.pos_config.id,
            },
        )
        cls.customer = cls.env["res.partner"].create(
            {"name": "POS Queue Customer"},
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
        other_channel = (
            self.env["queue.screen.channel"]
            .with_company(
                other_company,
            )
            .create(
                {
                    "name": "Other Company POS Queue",
                    "company_id": other_company.id,
                },
            )
        )

        with self.assertRaises(UserError):
            self.pos_config.queue_channel_id = other_channel

    def _create_order(self, **values):
        order_values = {
            "name": "POS Queue Order",
            "company_id": self.env.company.id,
            "config_id": self.pos_config.id,
            "session_id": self.pos_session.id,
            "partner_id": self.customer.id,
            "pos_reference": "POS/QUEUE/0001",
            "amount_tax": 0,
            "amount_total": 10,
            "amount_paid": 10,
            "amount_return": 0,
        }
        order_values.update(values)
        return self.env["pos.order"].create(order_values)

    def test_paid_order_creates_and_links_queue_entry(self):
        self.pos_config.write(
            {
                "queue_screen_enabled": True,
                "queue_channel_id": self.channel.id,
            },
        )
        order = self._create_order()

        self.assertTrue(order.action_pos_order_paid())

        self.assertEqual(order.state, "paid")
        self.assertTrue(order.queue_record_id)
        self.assertEqual(order.queue_record_id.pos_order_id, order)
        self.assertEqual(order.queue_record_id.queue_channel_id, self.channel)
        self.assertEqual(order.queue_number, order.queue_record_id.queue_number)
        self.assertEqual(order.queue_name, order.queue_record_id.name)

        loaded_order = order._load_pos_data_read(order, self.pos_config)[0]
        self.assertEqual(loaded_order["queue_number"], order.queue_number)
        self.assertEqual(loaded_order["queue_name"], order.queue_name)

    def test_paid_order_queue_creation_is_idempotent(self):
        self.pos_config.write(
            {
                "queue_screen_enabled": True,
                "queue_channel_id": self.channel.id,
            },
        )
        order = self._create_order()

        order.action_pos_order_paid()
        first_queue = order.queue_record_id
        order.action_pos_order_paid()

        self.assertEqual(order.queue_record_id, first_queue)
        self.assertEqual(
            self.env["queue.screen.record"].search_count(
                [("pos_order_id", "=", order.id)],
            ),
            1,
        )

    def test_database_prevents_duplicate_queue_for_order(self):
        self.pos_config.write(
            {
                "queue_screen_enabled": True,
                "queue_channel_id": self.channel.id,
            },
        )
        order = self._create_order()
        order.action_pos_order_paid()

        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["queue.screen.record"].create(
                {
                    "queue_channel_id": self.channel.id,
                    "queue_number": order.queue_record_id.queue_number + 1,
                    "pos_order_id": order.id,
                },
            )

    def test_paid_order_without_queue_configuration_is_ignored(self):
        order = self._create_order()

        order.action_pos_order_paid()

        self.assertFalse(order.queue_record_id)

    def test_authorized_operator_fulfills_pos_queue(self):
        self.pos_config.write(
            {
                "queue_screen_enabled": True,
                "queue_channel_id": self.channel.id,
            },
        )
        order = self._create_order()
        order.action_pos_order_paid()
        operator = self.env["res.users"].create(
            {
                "name": "POS Queue Fulfillment Operator",
                "login": "pos-queue-fulfillment-operator",
                "company_id": self.env.company.id,
                "company_ids": [(6, 0, [self.env.company.id])],
                "group_ids": [
                    (
                        6,
                        0,
                        [
                            self.env.ref(
                                "dn_queue_screen_pos.group_queue_screen_pos_operator",
                            ).id,
                        ],
                    ),
                ],
            },
        )
        self.channel.responsible_ids = [(4, operator.id)]
        queue = order.queue_record_id.with_user(operator)

        with patch.object(
            type(self.channel),
            "_screen_notify",
            autospec=True,
            return_value=None,
        ):
            queue.queue_room = 4
            queue.queue_call()
            queue.queue_skip()
            queue.queue_call()
            queue.queue_done()

        self.assertEqual(queue.state, "done")
        self.assertEqual(queue.queue_room, 4)
        self.assertEqual(queue.pos_order_id, order)
        self.assertEqual(queue.pos_reference, order.pos_reference)
        self.assertEqual(queue.pos_customer_id, self.customer)
        self.assertEqual(queue.pos_amount_total, order.amount_total)

    def test_cancelled_order_does_not_create_queue(self):
        self.pos_config.write(
            {
                "queue_screen_enabled": True,
                "queue_channel_id": self.channel.id,
            },
        )
        order = self._create_order()
        order.state = "cancel"
        order._ensure_queue_record()

        self.assertFalse(order.queue_record_id)

    def test_paid_refund_does_not_create_queue(self):
        self.pos_config.write(
            {
                "queue_screen_enabled": True,
                "queue_channel_id": self.channel.id,
            },
        )
        refund = self._create_order(
            name="POS Queue Refund",
            is_refund=True,
            amount_total=-10,
            amount_paid=-10,
        )

        refund.action_pos_order_paid()

        self.assertFalse(refund.queue_record_id)
