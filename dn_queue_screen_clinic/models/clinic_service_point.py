"""Company-safe clinic service-point configuration."""

from odoo import api, fields, models
from odoo.exceptions import ValidationError


class ClinicServicePoint(models.Model):
    """Map one clinic department or service point to one queue channel."""

    _name = "clinic.queue.service.point"
    _description = "Clinic Queue Service Point"
    _order = "name, id"

    name = fields.Char(required=True, index=True)
    active = fields.Boolean(default=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    queue_channel_id = fields.Many2one(
        comodel_name="queue.screen.channel",
        string="Queue Channel",
        required=True,
        check_company=True,
        ondelete="restrict",
        index=True,
        domain="[('company_id', '=', company_id)]",
    )

    _name_company_unique = models.Constraint(
        "UNIQUE(name, company_id)",
        "A clinic service point name must be unique within its company.",
    )

    @api.constrains("company_id", "queue_channel_id")
    def _check_queue_channel_company(self):
        for service_point in self:
            if service_point.queue_channel_id.company_id != service_point.company_id:
                raise ValidationError(
                    self.env._(
                        "The queue channel must belong to the same company as the "
                        "clinic service point.",
                    ),
                )
