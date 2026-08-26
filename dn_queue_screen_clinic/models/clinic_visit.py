"""Auditable parent visits for multi-service-point patient routing."""

from odoo import fields, models


class ClinicQueueVisit(models.Model):
    """Group the independent queue stages of one clinic visit."""

    _name = "clinic.queue.visit"
    _description = "Clinic Queue Visit"
    _order = "started_at desc, id desc"

    name = fields.Char(compute="_compute_name")
    patient_id = fields.Many2one(
        comodel_name="res.partner",
        string="Patient",
        required=True,
        readonly=True,
        ondelete="restrict",
        index=True,
    )
    company_id = fields.Many2one(
        comodel_name="res.company",
        required=True,
        readonly=True,
        index=True,
    )
    started_at = fields.Datetime(
        required=True,
        readonly=True,
        default=fields.Datetime.now,
        index=True,
    )
    checkin_ids = fields.One2many(
        comodel_name="clinic.queue.checkin",
        inverse_name="visit_id",
        string="Queue Stages",
        readonly=True,
    )

    def _compute_name(self):
        for visit in self:
            visit.name = self.env._("Clinic Visit %(number)06d", number=visit.id or 0)
