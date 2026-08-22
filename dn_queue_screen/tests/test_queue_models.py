"""Tests for queue channel validation and queue record transitions."""

from unittest.mock import patch

from psycopg2 import IntegrityError

from odoo import fields
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import TransactionCase, tagged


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

    def test_queue_name_uses_channel_format(self):
        self.assertEqual(self.queue.name, "A001")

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
