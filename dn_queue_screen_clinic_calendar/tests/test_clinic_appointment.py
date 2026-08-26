"""Tests for optional calendar appointment check-in."""

from datetime import timedelta
from unittest.mock import patch

from odoo import fields
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestClinicAppointmentCheckin(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.channel = cls.env["queue.screen.channel"].create(
            {"name": "Appointment Registration"},
        )
        cls.service_point = cls.env["clinic.queue.service.point"].create(
            {
                "name": "Appointment Registration",
                "queue_channel_id": cls.channel.id,
            },
        )
        cls.patient = cls.env["res.partner"].create(
            {"name": "Expected Clinic Patient"},
        )

    def _create_appointment(self, **values):
        start = fields.Datetime.now()
        appointment_values = {
            "name": "Clinic Appointment",
            "start": start,
            "stop": start + timedelta(hours=1),
            "partner_ids": [(6, 0, [self.patient.id, self.env.user.partner_id.id])],
            "clinic_patient_id": self.patient.id,
            "clinic_service_point_id": self.service_point.id,
        }
        appointment_values.update(values)
        return self.env["calendar.event"].create(appointment_values)

    def _create_operator(self):
        return self.env["res.users"].create(
            {
                "name": "Appointment Operator",
                "login": "clinic-appointment-operator",
                "company_id": self.env.company.id,
                "company_ids": [(6, 0, [self.env.company.id])],
                "group_ids": [
                    (
                        6,
                        0,
                        [
                            self.env.ref(
                                "dn_queue_screen_clinic.group_queue_screen_clinic_operator",
                            ).id,
                        ],
                    ),
                ],
            },
        )

    def test_appointment_action_checks_in_expected_patient(self):
        appointment = self._create_appointment()

        action = appointment.action_clinic_checkin()
        checkin = self.env["clinic.queue.checkin"].browse(action["res_id"])

        self.assertEqual(checkin.appointment_id, appointment)
        self.assertEqual(checkin.patient_id, self.patient)
        self.assertEqual(checkin.service_point_id, self.service_point)
        self.assertTrue(checkin.queue_record_id)
        self.assertEqual(appointment.clinic_checkin_id, checkin)

    def test_appointment_cannot_be_checked_in_twice(self):
        appointment = self._create_appointment()
        first_action = appointment.action_clinic_checkin()
        first_checkin = self.env["clinic.queue.checkin"].browse(
            first_action["res_id"],
        )
        with patch.object(
            type(self.channel),
            "_screen_notify",
            autospec=True,
            return_value=None,
        ):
            first_checkin.action_queue_cancel()

        with self.assertRaises(ValidationError):
            appointment.action_clinic_checkin()

    def test_walk_in_checkin_remains_available(self):
        checkin = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.patient.id,
                "service_point_id": self.service_point.id,
            },
        )

        self.assertFalse(checkin.appointment_id)
        self.assertTrue(checkin.queue_record_id)

    def test_clinic_patient_must_be_appointment_attendee(self):
        start = fields.Datetime.now()

        with self.assertRaises(ValidationError):
            self.env["calendar.event"].create(
                {
                    "name": "Invalid Clinic Appointment",
                    "start": start,
                    "stop": start + timedelta(hours=1),
                    "partner_ids": [(6, 0, [self.env.user.partner_id.id])],
                    "clinic_patient_id": self.patient.id,
                    "clinic_service_point_id": self.service_point.id,
                },
            )

    def test_unassigned_operator_cannot_check_in_appointment(self):
        operator = self._create_operator()
        appointment = self._create_appointment(
            user_id=operator.id,
            partner_ids=[(6, 0, [self.patient.id, operator.partner_id.id])],
        )

        with self.assertRaises(AccessError):
            appointment.with_user(operator).action_clinic_checkin()

    def test_calendar_dependency_is_optional_for_base_clinic(self):
        base_module = self.env["ir.module.module"].search(
            [("name", "=", "dn_queue_screen_clinic")],
            limit=1,
        )
        dependency_names = base_module.dependencies_id.mapped("depend_id.name")

        self.assertNotIn("calendar", dependency_names)
        self.assertIn("appointment_id", self.env["clinic.queue.checkin"]._fields)
