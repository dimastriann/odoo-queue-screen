"""Expose queue options on the Point of Sale settings page."""

from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    pos_queue_screen_enabled = fields.Boolean(
        related="pos_config_id.queue_screen_enabled",
        readonly=False,
    )
    pos_queue_channel_id = fields.Many2one(
        related="pos_config_id.queue_channel_id",
        readonly=False,
    )
