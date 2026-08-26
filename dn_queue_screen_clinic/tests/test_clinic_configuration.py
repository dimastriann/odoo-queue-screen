"""Tests for clinic queue service-point configuration."""

from unittest.mock import patch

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
        cls.patient = cls.env["res.partner"].create({"name": "Clinic Patient"})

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

    def test_operator_checkin_creates_privacy_safe_queue(self):
        operator = self._create_user(
            "Check-in Operator",
            "clinic-checkin-operator",
            self.env.ref("dn_queue_screen_clinic.group_queue_screen_clinic_operator"),
        )
        self.channel.responsible_ids = [(4, operator.id)]

        checkin = (
            self.env["clinic.queue.checkin"]
            .with_user(operator)
            .create(
                {
                    "patient_id": self.patient.id,
                    "service_point_id": self.service_point.id,
                },
            )
        )

        self.assertTrue(checkin.checked_in_at)
        self.assertEqual(checkin.queue_record_id.queue_channel_id, self.channel)
        self.assertEqual(checkin.queue_state, "in_queue")
        payload = checkin.queue_record_id._get_notification_payload()
        with patch.object(
            type(self.channel),
            "_screen_notify",
            autospec=True,
            return_value=None,
        ):
            checkin.queue_record_id.queue_call()
        public_state = self.channel._get_queue_screen_data()
        self.assertNotIn("patient_id", payload)
        self.assertNotIn("patient", payload)
        self.assertNotIn(self.patient.name, payload.values())
        self.assertNotIn(self.patient.name, str(public_state))

    def test_operator_cannot_check_in_to_unassigned_service_point(self):
        operator = self._create_user(
            "Unassigned Clinic Operator",
            "unassigned-clinic-operator",
            self.env.ref("dn_queue_screen_clinic.group_queue_screen_clinic_operator"),
        )

        with self.assertRaises(AccessError):
            self.env["clinic.queue.checkin"].with_user(operator).create(
                {
                    "patient_id": self.patient.id,
                    "service_point_id": self.service_point.id,
                },
            )

    def test_duplicate_active_checkin_is_serialized_and_rejected(self):
        Checkin = self.env["clinic.queue.checkin"]
        with patch.object(
            type(Checkin),
            "_lock_active_checkin_key",
            autospec=True,
            wraps=type(Checkin)._lock_active_checkin_key,
        ) as lock_key:
            Checkin.create(
                {
                    "patient_id": self.patient.id,
                    "service_point_id": self.service_point.id,
                },
            )
            with self.assertRaises(ValidationError):
                Checkin.create(
                    {
                        "patient_id": self.patient.id,
                        "service_point_id": self.service_point.id,
                    },
                )

        self.assertEqual(lock_key.call_count, 2)
        self.assertEqual(
            Checkin.search_count(
                [
                    ("patient_id", "=", self.patient.id),
                    ("service_point_id", "=", self.service_point.id),
                ],
            ),
            1,
        )

    def test_patient_can_check_in_again_after_terminal_queue(self):
        first_checkin = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
            },
        )
        with patch.object(
            type(self.channel),
            "_screen_notify",
            autospec=True,
            return_value=None,
        ):
            first_checkin.queue_record_id.queue_cancel()

        second_checkin = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
            },
        )

        self.assertNotEqual(first_checkin, second_checkin)
        self.assertNotEqual(
            first_checkin.queue_record_id,
            second_checkin.queue_record_id,
        )

    def test_operator_assigns_room_and_completes_consultation(self):
        operator = self._create_user(
            "Consultation Operator",
            "clinic-consultation-operator",
            self.env.ref("dn_queue_screen_clinic.group_queue_screen_clinic_operator"),
        )
        self.channel.write(
            {
                "responsible_ids": [(4, operator.id)],
                "with_room": True,
            },
        )
        checkin = (
            self.env["clinic.queue.checkin"]
            .with_user(operator)
            .create(
                {
                    "patient_id": self.patient.id,
                    "service_point_id": self.service_point.id,
                },
            )
        )

        with patch.object(
            type(self.channel),
            "_screen_notify",
            autospec=True,
            return_value=None,
        ):
            checkin.action_assign_to_me()
            checkin.consultation_room = 12
            checkin.action_queue_call()
            checkin.action_queue_skip()
            checkin.action_queue_call()
            checkin.action_queue_done()

        self.assertEqual(checkin.practitioner_id, operator)
        self.assertEqual(checkin.queue_record_id.queue_room, 12)
        self.assertEqual(checkin.queue_state, "done")
        self.assertTrue(checkin.queue_record_id.completed_at)

    def test_practitioner_must_be_responsible_for_channel(self):
        unrelated_operator = self._create_user(
            "Unrelated Practitioner",
            "unrelated-clinic-practitioner",
            self.env.ref("dn_queue_screen_clinic.group_queue_screen_clinic_operator"),
        )
        checkin = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
            },
        )

        with self.assertRaises(ValidationError):
            checkin.practitioner_id = unrelated_operator

    def test_operator_cannot_change_patient_or_origin(self):
        operator = self._create_user(
            "Immutable Check-in Operator",
            "immutable-clinic-checkin-operator",
            self.env.ref("dn_queue_screen_clinic.group_queue_screen_clinic_operator"),
        )
        self.channel.responsible_ids = [(4, operator.id)]
        checkin = (
            self.env["clinic.queue.checkin"]
            .with_user(operator)
            .create(
                {
                    "patient_id": self.patient.id,
                    "service_point_id": self.service_point.id,
                },
            )
        )
        other_patient = self.env["res.partner"].create({"name": "Other Patient"})

        with self.assertRaises(AccessError):
            checkin.write({"patient_id": other_patient.id})

    def test_public_consultation_state_contains_only_ticket_and_room(self):
        self.channel.with_room = True
        checkin = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
                "consultation_room": 7,
            },
        )
        with patch.object(
            type(self.channel),
            "_screen_notify",
            autospec=True,
            return_value=None,
        ):
            checkin.action_queue_call()

        public_state = self.channel._get_queue_screen_data()

        self.assertEqual(public_state["active_queue"]["name"], checkin.queue_name)
        self.assertEqual(public_state["active_queue"]["room"], 7)
        self.assertNotIn(self.patient.name, str(public_state))
        self.assertNotIn("patient", str(public_state).lower())

    def test_unassigned_operator_cannot_read_patient_details(self):
        checkin = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
            },
        )
        operator = self._create_user(
            "Privacy Restricted Operator",
            "privacy-restricted-clinic-operator",
            self.env.ref("dn_queue_screen_clinic.group_queue_screen_clinic_operator"),
        )

        visible = self.env["clinic.queue.checkin"].with_user(operator).search([])

        self.assertNotIn(checkin, visible)

    def _complete_checkin(self, checkin):
        with patch.object(
            type(checkin.service_point_id.queue_channel_id),
            "_screen_notify",
            autospec=True,
            return_value=None,
        ):
            checkin.action_queue_call()
            checkin.action_queue_done()

    def _create_route_destination(self, name, operator=None, company=None):
        company = company or self.company
        values = {"name": f"{name} Queue", "company_id": company.id}
        if operator:
            values["responsible_ids"] = [(6, 0, [operator.id])]
        channel = self.env["queue.screen.channel"].with_company(company).create(values)
        return (
            self.env["clinic.queue.service.point"]
            .with_company(company)
            .create(
                {
                    "name": name,
                    "company_id": company.id,
                    "queue_channel_id": channel.id,
                },
            )
        )

    def test_completed_stage_routes_to_distinct_audited_queue(self):
        destination = self._create_route_destination("Consultation")
        first_stage = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
            },
        )
        self._complete_checkin(first_stage)

        second_stage = first_stage.action_route_to_service_point(destination)

        self.assertEqual(second_stage.visit_id, first_stage.visit_id)
        self.assertEqual(second_stage.previous_checkin_id, first_stage)
        self.assertEqual(second_stage.patient_id, self.patient)
        self.assertNotEqual(second_stage.queue_record_id, first_stage.queue_record_id)
        self.assertNotEqual(
            second_stage.queue_record_id.queue_channel_id,
            first_stage.queue_record_id.queue_channel_id,
        )
        self.assertEqual(
            first_stage.visit_id.checkin_ids,
            first_stage | second_stage,
        )

    def test_routing_rejects_service_point_loop(self):
        destination = self._create_route_destination("Laboratory")
        first_stage = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
            },
        )
        self._complete_checkin(first_stage)
        second_stage = first_stage.action_route_to_service_point(destination)
        self._complete_checkin(second_stage)

        with self.assertRaises(ValidationError):
            second_stage.action_route_to_service_point(self.service_point)

    def test_routing_rejects_second_active_stage(self):
        destination = self._create_route_destination("Cashier")
        another_destination = self._create_route_destination("Pharmacy")
        first_stage = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
            },
        )
        self._complete_checkin(first_stage)
        first_stage.action_route_to_service_point(destination)

        with self.assertRaises(ValidationError):
            first_stage.action_route_to_service_point(another_destination)

    def test_routing_rejects_cross_company_destination(self):
        other_company = self.env["res.company"].create({"name": "Routing Clinic"})
        self.env.user.company_ids = [(4, other_company.id)]
        destination = self._create_route_destination(
            "Remote Laboratory",
            company=other_company,
        )
        first_stage = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
            },
        )
        self._complete_checkin(first_stage)

        with self.assertRaises(ValidationError):
            first_stage.action_route_to_service_point(destination)

    def test_operator_must_be_assigned_to_route_destination(self):
        operator = self._create_user(
            "Routing Operator",
            "clinic-routing-operator",
            self.env.ref("dn_queue_screen_clinic.group_queue_screen_clinic_operator"),
        )
        self.channel.responsible_ids = [(4, operator.id)]
        destination = self._create_route_destination("Restricted Pharmacy")
        first_stage = (
            self.env["clinic.queue.checkin"]
            .with_user(operator)
            .create(
                {
                    "patient_id": self.patient.id,
                    "service_point_id": self.service_point.id,
                },
            )
        )
        self._complete_checkin(first_stage)

        with self.assertRaises(AccessError):
            first_stage.action_route_to_service_point(destination)
