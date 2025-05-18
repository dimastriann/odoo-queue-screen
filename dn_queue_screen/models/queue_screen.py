from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class QueueChannelRecord(models.Model):
    _name = "queue.screen.record"
    _description = "Queue Record/Line"

    name = fields.Char(string="Queue Name", required=True, compute="_compute_queue_name", store=True)
    company_id = fields.Many2one(related="queue_channel_id.company_id", store=True)
    queue_channel_id = fields.Many2one(
        comodel_name="queue.screen.channel",
        string="Queue Channel",
        required=True,
        ondelete="cascade",
        index=True,
    )
    state = fields.Selection(
        selection=[
            ("in_queue", "In Queue"),
            ("on_call", "On Call"),
            ("skip", "Skip"),
            ("done", "Done"),
            ("cancel", "Cancel"),
        ],
        default="in_queue"
    )
    with_room = fields.Boolean(related="queue_channel_id.with_room", store=True)
    queue_number = fields.Integer(required=True)
    queue_room = fields.Integer()

    @api.depends(
        "queue_number",
        "queue_channel_id.queue_prefix",
        "queue_channel_id.queue_padding"
    )
    def _compute_queue_name(self):
        for record in self:
            channel_id = record.queue_channel_id
            padding = channel_id.queue_padding or 3
            prefix = channel_id.queue_prefix or ""
            record.name = f"{prefix}{record.queue_number:0{padding}d}"

    def queue_call(self):
        return self.queue_channel_id._screen_notify(
            "queue_call",
            {
                "id": self.id,
                "name": self.name,
                "number": self.queue_number,
                "room": self.queue_room,
            }
        )

    def queue_skip(self):
        return self.queue_channel_id._screen_notify(
            "queue_skip",
            {
                "id": self.id,
                "name": self.name,
                "number": self.queue_number,
                "room": self.queue_room,
            }
        )

    def queue_done(self):
        return self.queue_channel_id._screen_notify(
            "queue_done",
            {
                "id": self.id,
                "name": self.name,
                "number": self.queue_number,
                "room": self.queue_room,
            }
        )

