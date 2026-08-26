"""Link clinic check-ins to optional calendar appointments."""

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class ClinicQueueCheckin(models.Model):
    _inherit = "clinic.queue.checkin"

    appointment_id = fields.Many2one(
        comodel_name="calendar.event",
        string="Appointment",
        readonly=True,
        copy=False,
        ondelete="restrict",
        index=True,
        groups="dn_queue_screen_clinic.group_queue_screen_clinic_operator",
    )

    _appointment_unique = models.Constraint(
        "UNIQUE(appointment_id)",
        "An appointment can be checked in only once.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            appointment = (
                self.env["calendar.event"]
                .browse(
                    vals.get("appointment_id"),
                )
                .exists()
            )
            if not appointment:
                continue
            appointment.check_access("read")
            self.env.cr.execute(
                "SELECT pg_advisory_xact_lock(%s, %s)",
                [-2_147_483_646, appointment.id],
            )
            if appointment.clinic_patient_id.id != vals.get(
                "patient_id",
            ) or appointment.clinic_service_point_id.id != vals.get("service_point_id"):
                raise ValidationError(
                    self.env._(
                        "The check-in patient and service point must match the "
                        "appointment.",
                    ),
                )
            if self.search_count([("appointment_id", "=", appointment.id)]):
                raise ValidationError(
                    self.env._("This appointment has already been checked in."),
                )
        return super().create(vals_list)

    def write(self, vals):
        if "appointment_id" in vals and not self.env.su:
            raise AccessError(
                self.env._("The appointment linked at check-in cannot be changed."),
            )
        return super().write(vals)
