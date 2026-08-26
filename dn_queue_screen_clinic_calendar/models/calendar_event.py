"""Optional clinic semantics for Odoo calendar appointments."""

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class CalendarEvent(models.Model):
    _inherit = "calendar.event"

    clinic_patient_id = fields.Many2one(
        comodel_name="res.partner",
        string="Clinic Patient",
        ondelete="restrict",
        groups="dn_queue_screen_clinic.group_queue_screen_clinic_operator",
    )
    clinic_service_point_id = fields.Many2one(
        comodel_name="clinic.queue.service.point",
        string="Clinic Service Point",
        ondelete="restrict",
        groups="dn_queue_screen_clinic.group_queue_screen_clinic_operator",
    )
    clinic_checkin_id = fields.Many2one(
        comodel_name="clinic.queue.checkin",
        string="Clinic Check-in",
        compute="_compute_clinic_checkin_id",
        groups="dn_queue_screen_clinic.group_queue_screen_clinic_operator",
    )

    @api.depends("clinic_patient_id", "clinic_service_point_id")
    def _compute_clinic_checkin_id(self):
        checkins = self.env["clinic.queue.checkin"].search(
            [("appointment_id", "in", self.ids)],
        )
        checkin_by_event = {checkin.appointment_id.id: checkin for checkin in checkins}
        for event in self:
            event.clinic_checkin_id = checkin_by_event.get(event.id)

    @api.constrains("clinic_patient_id", "clinic_service_point_id", "partner_ids")
    def _check_clinic_appointment(self):
        for event in self:
            if bool(event.clinic_patient_id) != bool(event.clinic_service_point_id):
                raise ValidationError(
                    self.env._(
                        "A clinic appointment requires both a patient and service point.",
                    ),
                )
            if (
                event.clinic_patient_id
                and event.clinic_patient_id not in event.partner_ids
            ):
                raise ValidationError(
                    self.env._("The clinic patient must be an appointment attendee."),
                )

    def action_clinic_checkin(self):
        self.ensure_one()
        self.check_access("read")
        if not self.clinic_patient_id or not self.clinic_service_point_id:
            raise ValidationError(
                self.env._("Configure the clinic patient and service point first."),
            )
        checkin = self.env["clinic.queue.checkin"].create(
            {
                "patient_id": self.clinic_patient_id.id,
                "service_point_id": self.clinic_service_point_id.id,
                "appointment_id": self.id,
            },
        )
        return {
            "type": "ir.actions.act_window",
            "res_model": "clinic.queue.checkin",
            "res_id": checkin.id,
            "view_mode": "form",
            "target": "current",
        }
