"""Tests for queue channel validation and queue record transitions."""

import threading
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from psycopg2 import IntegrityError

from odoo import SUPERUSER_ID, api, fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.modules.registry import Registry
from odoo.tests import BaseCase, TransactionCase, get_db_name, tagged


@tagged("post_install", "-at_install")
class TestQueueModels(TransactionCase):
    """Verify server-side queue invariants and operator actions."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.operator = cls.env.ref("base.user_admin")
        cls.channel = (
            cls.env["queue.screen.channel"]
            .with_user(cls.operator)
            .create(
                {
                    "name": "Clinic",
                    "queue_prefix": "A",
                    "responsible_ids": [(6, 0, [cls.operator.id])],
                },
            )
        )
        cls.queue = (
            cls.env["queue.screen.record"]
            .with_user(cls.operator)
            .create(
                {
                    "queue_channel_id": cls.channel.id,
                    "queue_number": 1,
                    "queue_room": 2,
                },
            )
        )

    def _patch_notifications(self):
        return patch.object(
            type(self.channel),
            "_screen_notify",
            autospec=True,
            return_value=None,
        )

    def _create_queue_user(self, name, group_xmlid):
        return self.env["res.users"].create(
            {
                "name": name,
                "login": f"{name.lower().replace(' ', '-')}-queue-test",
                "company_id": self.env.company.id,
                "company_ids": [(6, 0, [self.env.company.id])],
                "group_ids": [(6, 0, [self.env.ref(group_xmlid).id])],
            },
        )

    def test_queue_name_uses_channel_format(self):
        self.assertEqual(self.queue.name, "A001")

    def test_queue_number_is_allocated_automatically(self):
        records = self.env["queue.screen.record"].create(
            [
                {"queue_channel_id": self.channel.id},
                {"queue_channel_id": self.channel.id},
            ],
        )

        self.assertEqual(records.mapped("queue_number"), [2, 3])
        self.assertEqual(records.mapped("name"), ["A002", "A003"])

    def test_each_channel_has_an_independent_sequence(self):
        other_channel = self.env["queue.screen.channel"].create(
            {"name": "Pharmacy", "queue_prefix": "P"},
        )

        record = self.env["queue.screen.record"].create(
            {"queue_channel_id": other_channel.id},
        )

        self.assertEqual(record.queue_number, 1)
        self.assertEqual(record.name, "P001")

    def test_manager_import_advances_automatic_sequence(self):
        imported_record = self.env["queue.screen.record"].create(
            {"queue_channel_id": self.channel.id, "queue_number": 10},
        )
        automatic_record = self.env["queue.screen.record"].create(
            {"queue_channel_id": self.channel.id},
        )

        self.assertEqual(imported_record.queue_number, 10)
        self.assertEqual(automatic_record.queue_number, 11)

    def test_queue_number_must_be_positive(self):
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["queue.screen.record"].create(
                {
                    "queue_channel_id": self.channel.id,
                    "queue_number": 0,
                },
            )

    def test_queue_number_is_unique_per_channel(self):
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["queue.screen.record"].create(
                {
                    "queue_channel_id": self.channel.id,
                    "queue_number": self.queue.queue_number,
                },
            )

    def test_queue_padding_range(self):
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["queue.screen.channel"].create(
                {
                    "name": "Invalid Padding",
                    "queue_padding": 0,
                },
            )

    def test_queue_history_limit_range(self):
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["queue.screen.channel"].create(
                {
                    "name": "Invalid History Limit",
                    "queue_history_limit": 21,
                },
            )

    def test_queue_lifecycle(self):
        with self._patch_notifications() as notify:
            self.assertTrue(self.queue.queue_call())
            self.assertEqual(self.queue.state, "on_call")
            self.assertTrue(self.queue.called_at)
            self.assertEqual(self.channel.current_queue_record_id, self.queue)

            self.assertTrue(self.queue.queue_skip())
            self.assertEqual(self.queue.state, "skip")
            self.assertFalse(self.channel.current_queue_record_id)

            self.assertTrue(self.queue.queue_call())
            self.assertTrue(self.queue.queue_done())
            self.assertEqual(self.queue.state, "done")
            self.assertTrue(self.queue.completed_at)
            self.assertFalse(self.channel.current_queue_record_id)
            self.assertEqual(notify.call_count, 4)

    def test_invalid_transition_is_rejected(self):
        with self.assertRaises(UserError):
            self.queue.queue_done()

    def test_queue_state_cannot_be_written_directly(self):
        with self.assertRaises(AccessError):
            self.queue.write({"state": "done"})

    def test_cancel_is_terminal(self):
        with self._patch_notifications():
            self.assertTrue(self.queue.queue_cancel())
        with self.assertRaises(UserError):
            self.queue.queue_call()

    def test_clean_queue_removes_records(self):
        with self._patch_notifications() as notify:
            self.assertTrue(self.channel.action_clean_queue())
        self.assertFalse(self.queue.exists())
        notify.assert_called_once()

    def test_call_next_selects_oldest_waiting_queue(self):
        later_queues = self.env["queue.screen.record"].create(
            [
                {"queue_channel_id": self.channel.id},
                {"queue_channel_id": self.channel.id},
            ],
        )

        with self._patch_notifications() as notify:
            self.assertTrue(self.channel.action_call_next())

        self.assertEqual(self.queue.state, "on_call")
        self.assertEqual(later_queues.mapped("state"), ["in_queue", "in_queue"])
        self.assertEqual(self.channel.current_queue_record_id, self.queue)
        notify.assert_called_once()

    def test_call_next_reports_empty_queue(self):
        with self._patch_notifications():
            self.queue.queue_cancel()

        with self.assertRaisesRegex(UserError, "No customers are waiting"):
            self.channel.action_call_next()

    def test_call_next_isolated_to_selected_channel(self):
        other_channel = self.env["queue.screen.channel"].create(
            {"name": "Other Call Queue"},
        )
        other_queue = self.env["queue.screen.record"].create(
            {"queue_channel_id": other_channel.id},
        )

        with self._patch_notifications():
            self.channel.action_call_next()

        self.assertEqual(self.queue.state, "on_call")
        self.assertEqual(other_queue.state, "in_queue")

    def test_regenerate_access_token(self):
        previous_token = self.channel.access_token
        self.assertTrue(self.channel.action_regenerate_access_token())
        self.assertNotEqual(self.channel.access_token, previous_token)
        self.assertEqual(len(self.channel.access_token), 32)

    def test_screen_data_restores_recent_and_active_queues(self):
        older_call = fields.Datetime.subtract(fields.Datetime.now(), minutes=2)
        newer_call = fields.Datetime.subtract(fields.Datetime.now(), minutes=1)
        records = self.env["queue.screen.record"].create(
            [
                {
                    "queue_channel_id": self.channel.id,
                    "queue_number": 2,
                    "state": "on_call",
                    "called_at": older_call,
                },
                {
                    "queue_channel_id": self.channel.id,
                    "queue_number": 3,
                    "state": "skip",
                    "called_at": newer_call,
                },
                {
                    "queue_channel_id": self.channel.id,
                    "queue_number": 4,
                    "state": "done",
                    "called_at": fields.Datetime.now(),
                },
            ],
        )
        self.channel.current_queue_record_id = records[0]

        data = self.channel._get_queue_screen_data()

        self.assertEqual(data["active_queue"]["id"], records[0].id)
        self.assertEqual(
            [queue["id"] for queue in data["queue_list"]],
            [records[1].id, records[0].id],
        )
        self.assertNotIn("background_image", data)

    def test_responsible_user_requires_company_access(self):
        company = self.env["res.company"].create({"name": "Other Company"})
        restricted_user = self.env["res.users"].create(
            {
                "name": "Restricted Operator",
                "login": "restricted-queue-operator",
                "company_id": self.env.company.id,
                "company_ids": [(6, 0, [self.env.company.id])],
            },
        )
        self.channel.responsible_ids = restricted_user
        with self.assertRaises(ValidationError):
            self.channel.company_id = company

    def test_only_responsible_user_can_operate_queue(self):
        other_user = self.env["res.users"].create(
            {
                "name": "Other Operator",
                "login": "other-queue-operator",
                "company_id": self.env.company.id,
                "company_ids": [(6, 0, [self.env.company.id])],
            },
        )
        with self.assertRaises(AccessError):
            self.queue.with_user(other_user).sudo(False).queue_call()

    def test_operator_only_sees_and_operates_assigned_channels(self):
        assigned_operator = self._create_queue_user(
            "Assigned Operator",
            "dn_queue_screen.group_queue_screen_operator",
        )
        self.channel.responsible_ids = [(4, assigned_operator.id)]
        hidden_channel = self.env["queue.screen.channel"].create(
            {
                "name": "Hidden Channel",
                "responsible_ids": [(6, 0, [self.operator.id])],
            },
        )
        operator_channels = self.env["queue.screen.channel"].with_user(
            assigned_operator,
        )

        self.assertIn(self.channel, operator_channels.search([]))
        self.assertNotIn(hidden_channel, operator_channels.search([]))
        with self.assertRaises(AccessError):
            self.channel.with_user(assigned_operator).write({"name": "Changed"})

        queue = (
            self.env["queue.screen.record"]
            .with_user(assigned_operator)
            .create(
                {
                    "queue_channel_id": self.channel.id,
                },
            )
        )
        with self._patch_notifications():
            self.assertTrue(queue.queue_call())
        with self.assertRaises(AccessError):
            queue.unlink()

    def test_operator_cannot_create_record_for_unassigned_channel(self):
        assigned_operator = self._create_queue_user(
            "Limited Operator",
            "dn_queue_screen.group_queue_screen_operator",
        )
        with self.assertRaises(AccessError):
            self.env["queue.screen.record"].with_user(assigned_operator).create(
                {
                    "queue_channel_id": self.channel.id,
                },
            )

    def test_operator_cannot_call_next_for_unassigned_channel(self):
        unassigned_operator = self._create_queue_user(
            "Unassigned Call Next Operator",
            "dn_queue_screen.group_queue_screen_operator",
        )

        with self.assertRaises(AccessError):
            self.channel.with_user(unassigned_operator).action_call_next()

    def test_operator_cannot_assign_queue_number_manually(self):
        assigned_operator = self._create_queue_user(
            "Automatic Number Operator",
            "dn_queue_screen.group_queue_screen_operator",
        )
        self.channel.responsible_ids = [(4, assigned_operator.id)]

        with self.assertRaises(AccessError):
            self.env["queue.screen.record"].with_user(assigned_operator).create(
                {
                    "queue_channel_id": self.channel.id,
                    "queue_number": 20,
                },
            )

    def test_manager_can_configure_channels_without_responsibility(self):
        manager = self._create_queue_user(
            "Queue Manager",
            "dn_queue_screen.group_queue_screen_manager",
        )
        manager_channel = self.channel.with_user(manager)

        self.assertTrue(manager_channel.write({"name": "Managed Clinic"}))
        self.assertTrue(manager_channel.action_regenerate_access_token())


@tagged("post_install", "-at_install")
class TestQueueConcurrency(BaseCase):
    """Verify independent queue transactions cannot claim the same resource."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.registry = Registry(get_db_name())
        with cls.registry.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            cls.channel_id = env["queue.screen.channel"].create(
                {"name": "Concurrent Queue"},
            ).id
            cls.call_channel_id = env["queue.screen.channel"].create(
                {"name": "Concurrent Call Queue"},
            ).id
            env["queue.screen.record"].create(
                {"queue_channel_id": cls.call_channel_id},
            )

    @classmethod
    def tearDownClass(cls):
        with cls.registry.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            env["queue.screen.channel"].browse(
                [cls.channel_id, cls.call_channel_id],
            ).unlink()
        super().tearDownClass()

    def test_concurrent_queue_creation_allocates_unique_numbers(self):
        barrier = threading.Barrier(2)

        def create_queue():
            with self.registry.cursor() as cr:
                env = api.Environment(cr, SUPERUSER_ID, {})
                barrier.wait(timeout=5)
                return env["queue.screen.record"].create(
                    {"queue_channel_id": self.channel_id},
                ).queue_number

        with ThreadPoolExecutor(max_workers=2) as executor:
            numbers = [
                future.result(timeout=10)
                for future in [
                    executor.submit(create_queue),
                    executor.submit(create_queue),
                ]
            ]

        self.assertEqual(sorted(numbers), [1, 2])

    def test_concurrent_call_next_claims_queue_once(self):
        barrier = threading.Barrier(2)

        def call_next():
            try:
                with self.registry.cursor() as cr:
                    env = api.Environment(cr, SUPERUSER_ID, {})
                    channel = env["queue.screen.channel"].browse(
                        self.call_channel_id,
                    )
                    barrier.wait(timeout=5)
                    channel.action_call_next()
                    return channel.current_queue_record_id.id
            except UserError:
                return False

        with ThreadPoolExecutor(max_workers=2) as executor:
            results = [
                future.result(timeout=10)
                for future in [
                    executor.submit(call_next),
                    executor.submit(call_next),
                ]
            ]

        self.assertEqual(sum(bool(result) for result in results), 1)
