"""Privacy-safe patient check-in and queue creation."""

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class ClinicQueueCheckin(models.Model):
    """Keep patient identity authenticated and link it to a public queue ticket."""

    _name = "clinic.queue.checkin"
    _description = "Clinic Queue Check-in"
    _order = "checked_in_at desc, id desc"

    patient_id = fields.Many2one(
        comodel_name="res.partner",
        string="Patient",
        required=True,
        ondelete="restrict",
        index=True,
    )
    service_point_id = fields.Many2one(
        comodel_name="clinic.queue.service.point",
        string="Service Point",
        required=True,
        ondelete="restrict",
        index=True,
    )
    company_id = fields.Many2one(
        related="service_point_id.company_id",
        store=True,
        index=True,
    )
    queue_record_id = fields.Many2one(
        comodel_name="queue.screen.record",
        string="Queue Entry",
        required=True,
        readonly=True,
        copy=False,
        ondelete="restrict",
        index=True,
    )
    checked_in_at = fields.Datetime(
        required=True,
        readonly=True,
        copy=False,
        default=fields.Datetime.now,
        index=True,
    )
    visit_id = fields.Many2one(
        comodel_name="clinic.queue.visit",
        string="Clinic Visit",
        required=True,
        readonly=True,
        copy=False,
        ondelete="restrict",
        index=True,
    )
    previous_checkin_id = fields.Many2one(
        comodel_name="clinic.queue.checkin",
        string="Previous Queue Stage",
        readonly=True,
        copy=False,
        ondelete="restrict",
        index=True,
    )
    queue_state = fields.Selection(
        related="queue_record_id.state",
        string="Queue Status",
    )
    queue_name = fields.Char(
        related="queue_record_id.name",
        string="Queue Ticket",
    )
    practitioner_id = fields.Many2one(
        comodel_name="res.users",
        string="Practitioner / Operator",
        check_company=True,
        domain="[('company_ids', 'in', company_id)]",
        index=True,
    )
    consultation_room = fields.Integer(
        related="queue_record_id.queue_room",
        string="Consultation Room",
        readonly=False,
    )
    route_service_point_id = fields.Many2one(
        comodel_name="clinic.queue.service.point",
        string="Route to Service Point",
        check_company=True,
        domain="[('company_id', '=', company_id), ('id', '!=', service_point_id)]",
    )

    _queue_record_unique = models.Constraint(
        "UNIQUE(queue_record_id)",
        "A queue entry can belong to only one clinic check-in.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        """Create exactly one active check-in per patient and service point."""
        records = self.browse()
        for vals in vals_list:
            if vals.get("queue_record_id") and not self.env.su:
                raise ValidationError(
                    self.env._("Queue entries are assigned automatically at check-in."),
                )
            patient = self.env["res.partner"].browse(vals.get("patient_id")).exists()
            service_point = (
                self.env["clinic.queue.service.point"]
                .browse(
                    vals.get("service_point_id"),
                )
                .exists()
            )
            if not patient or not service_point:
                raise ValidationError(
                    self.env._(
                        "A valid patient and clinic service point are required.",
                    ),
                )
            visit = self.env["clinic.queue.visit"].browse(vals.get("visit_id")).exists()
            if visit and not (
                self.env.su or self.env.context.get("clinic_queue_routing")
            ):
                raise ValidationError(
                    self.env._("Queue stages can be linked to visits only by routing."),
                )
            service_point.check_access("read")
            service_point.queue_channel_id._check_responsible_user()
            if patient.company_id and patient.company_id != service_point.company_id:
                raise ValidationError(
                    self.env._(
                        "The patient must be shared or belong to the service point company.",
                    ),
                )
            if visit and (
                visit.patient_id != patient
                or visit.company_id != service_point.company_id
            ):
                raise ValidationError(
                    self.env._(
                        "The routed stage must keep the visit patient and company.",
                    ),
                )

            self._lock_active_checkin_key(patient, service_point)
            duplicate = self.search(
                [
                    ("patient_id", "=", patient.id),
                    ("service_point_id", "=", service_point.id),
                    ("queue_record_id.state", "in", ["in_queue", "on_call", "skip"]),
                ],
                limit=1,
            )
            if duplicate:
                raise ValidationError(
                    self.env._(
                        "Patient %(patient)s already has an active check-in at %(point)s.",
                        patient=patient.display_name,
                        point=service_point.display_name,
                    ),
                )

            queue_record = self.env["queue.screen.record"].create(
                {"queue_channel_id": service_point.queue_channel_id.id},
            )
            if not visit:
                visit = (
                    self.env["clinic.queue.visit"]
                    .sudo()
                    .create(
                        {
                            "patient_id": patient.id,
                            "company_id": service_point.company_id.id,
                        },
                    )
                )
            prepared_vals = dict(
                vals,
                queue_record_id=queue_record.id,
                visit_id=visit.id,
            )
            records |= super().create(prepared_vals)
        return records

    def _lock_active_checkin_key(self, patient, service_point):
        """Serialize active-check-in decisions across concurrent transactions."""
        self.env.cr.execute(
            "SELECT pg_advisory_xact_lock(%s, %s)",
            [-patient.id, service_point.id],
        )

    def write(self, vals):
        """Allow operators to update only consultation assignment details."""
        immutable_fields = {
            "patient_id",
            "service_point_id",
            "company_id",
            "queue_record_id",
            "checked_in_at",
            "visit_id",
            "previous_checkin_id",
        }
        if immutable_fields.intersection(vals) and not self.env.su:
            raise AccessError(
                self.env._("Patient check-in identity and origin cannot be changed."),
            )
        is_manager = self.env.user.has_group(
            "dn_queue_screen_clinic.group_queue_screen_clinic_manager",
        )
        operator_fields = {
            "practitioner_id",
            "consultation_room",
            "route_service_point_id",
        }
        if not self.env.su and not is_manager and set(vals).difference(operator_fields):
            raise AccessError(
                self.env._(
                    "Clinic operators can update only the practitioner and "
                    "consultation room.",
                ),
            )
        return super().write(vals)

    @api.constrains("practitioner_id", "service_point_id")
    def _check_practitioner_assignment(self):
        for checkin in self.filtered("practitioner_id"):
            channel = checkin.service_point_id.queue_channel_id
            if checkin.practitioner_id not in channel.responsible_ids:
                raise ValidationError(
                    self.env._(
                        "The practitioner or operator must be responsible for the "
                        "service point queue channel.",
                    ),
                )
            if checkin.company_id not in checkin.practitioner_id.company_ids:
                raise ValidationError(
                    self.env._(
                        "The practitioner or operator must have access to the "
                        "service point company.",
                    ),
                )

    def action_assign_to_me(self):
        self.write({"practitioner_id": self.env.user.id})
        return True

    def action_queue_call(self):
        return self.mapped("queue_record_id").queue_call()

    def action_queue_skip(self):
        return self.mapped("queue_record_id").queue_skip()

    def action_queue_done(self):
        return self.mapped("queue_record_id").queue_done()

    def action_queue_cancel(self):
        return self.mapped("queue_record_id").queue_cancel()

    def action_route(self):
        self.ensure_one()
        if not self.route_service_point_id:
            raise ValidationError(self.env._("Select a destination service point."))
        routed_checkin = self.action_route_to_service_point(
            self.route_service_point_id,
        )
        self.route_service_point_id = False
        return {
            "type": "ir.actions.act_window",
            "res_model": "clinic.queue.checkin",
            "res_id": routed_checkin.id,
            "view_mode": "form",
            "target": "current",
        }

    def action_route_to_service_point(self, service_point):
        """Create a new queue stage without reusing the completed public ticket."""
        self.ensure_one()
        service_point = service_point.exists()
        if not service_point:
            raise ValidationError(
                self.env._("Select a valid destination service point."),
            )
        service_point.ensure_one()
        self.check_access("read")
        service_point.check_access("read")
        if self.queue_state != "done":
            raise ValidationError(
                self.env._("Complete the current queue stage before routing."),
            )
        if service_point.company_id != self.company_id:
            raise ValidationError(
                self.env._("Patients cannot be routed across companies."),
            )

        self.env.cr.execute(
            "SELECT pg_advisory_xact_lock(%s, %s)",
            [-2_147_483_647, self.visit_id.id],
        )
        stages = self.visit_id.checkin_ids
        stages.invalidate_recordset(["queue_state", "service_point_id"])
        if stages.filtered(
            lambda stage: stage.queue_state in {"in_queue", "on_call", "skip"},
        ):
            raise ValidationError(
                self.env._("The clinic visit already has an active queue stage."),
            )
        if service_point in stages.service_point_id:
            raise ValidationError(
                self.env._("A clinic visit cannot return to an earlier service point."),
            )

        return self.with_context(clinic_queue_routing=True).create(
            {
                "patient_id": self.patient_id.id,
                "service_point_id": service_point.id,
                "visit_id": self.visit_id.id,
                "previous_checkin_id": self.id,
            },
        )
