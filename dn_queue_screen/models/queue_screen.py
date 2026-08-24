"""Queue record model and lifecycle operations."""

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class QueueChannelRecord(models.Model):
    """Represent one numbered entry in a queue channel."""

    _name = "queue.screen.record"
    _description = "Queue Record/Line"
    _order = "id desc"

    _queue_number_positive = models.Constraint(
        "CHECK(queue_number > 0)",
        "Queue number must be greater than zero.",
    )
    _queue_number_unique = models.Constraint(
        "UNIQUE(queue_channel_id, queue_number)",
        "Queue number must be unique within a channel.",
    )
    _queue_room_positive = models.Constraint(
        "CHECK(queue_room IS NULL OR queue_room >= 0)",
        "Room or counter number cannot be negative.",
    )

    name = fields.Char(
        string="Queue Name",
        required=True,
        compute="_compute_queue_name",
        store=True,
        precompute=True,
    )
    company_id = fields.Many2one(related="queue_channel_id.company_id", store=True)
    queue_channel_id = fields.Many2one(
        comodel_name="queue.screen.channel",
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
        default="in_queue",
        required=True,
        index=True,
        readonly=True,
    )
    with_room = fields.Boolean(related="queue_channel_id.with_room", store=True)
    queue_number = fields.Integer(required=True, index=True, readonly=True)
    queue_room = fields.Integer()
    called_at = fields.Datetime(readonly=True, copy=False)
    completed_at = fields.Datetime(readonly=True, copy=False)

    @api.model_create_multi
    def create(self, vals_list):
        """Allocate queue numbers server-side unless a manager imports one."""
        is_manager = self.env.su or self.env.user.has_group(
            "dn_queue_screen.group_queue_screen_manager",
        )
        prepared_vals_list = []
        manually_numbered_channels = self.env["queue.screen.channel"]
        for vals in vals_list:
            prepared_vals = dict(vals)
            channel = self.env["queue.screen.channel"].browse(
                prepared_vals.get("queue_channel_id"),
            )
            if "queue_number" in prepared_vals:
                if not is_manager:
                    raise AccessError(
                        self.env._(
                            "Only Queue Screen administrators can assign queue "
                            "numbers manually.",
                        ),
                    )
                manually_numbered_channels |= channel
            else:
                prepared_vals["queue_number"] = channel._next_queue_number()
            prepared_vals_list.append(prepared_vals)
        records = super().create(prepared_vals_list)
        for channel in manually_numbered_channels:
            highest_number = max(
                records.filtered(
                    lambda record, current_channel=channel: (
                        record.queue_channel_id == current_channel
                    ),
                ).mapped("queue_number"),
                default=0,
            )
            sequence = channel.queue_sequence_id.sudo()
            if sequence.number_next_actual <= highest_number:
                sequence.number_next_actual = highest_number + 1
        return records

    @api.depends(
        "queue_number",
        "queue_channel_id.queue_prefix",
        "queue_channel_id.queue_padding",
    )
    def _compute_queue_name(self):
        for record in self:
            channel_id = record.queue_channel_id
            padding = channel_id.queue_padding or 3
            prefix = channel_id.queue_prefix or ""
            record.name = f"{prefix}{record.queue_number:0{padding}d}"

    def _get_notification_payload(self):
        self.ensure_one()
        return {
            "id": self.id,
            "name": self.name,
            "number": self.queue_number,
            "room": self.queue_room,
            "state": self.state,
        }

    def write(self, vals):
        lifecycle_fields = {"state", "called_at", "completed_at"}
        if lifecycle_fields.intersection(vals) and not self.env.su:
            raise AccessError(
                self.env._(
                    "Queue status can only be changed with the queue action buttons.",
                ),
            )
        return super().write(vals)

    def _transition_to(self, target_state):
        allowed_sources = {
            "on_call": {"in_queue", "on_call", "skip"},
            "skip": {"on_call"},
            "done": {"on_call"},
            "cancel": {"in_queue", "on_call", "skip"},
        }
        notification_types = {
            "on_call": "queue_call",
            "skip": "queue_skip",
            "done": "queue_done",
            "cancel": "queue_cancel",
        }
        for record in self:
            record.queue_channel_id._check_responsible_user()
            if record.state not in allowed_sources.get(target_state, set()):
                raise UserError(
                    record.env._(
                        "Queue %(queue)s cannot move from %(from_state)s to "
                        "%(to_state)s.",
                        queue=record.display_name,
                        from_state=record.state,
                        to_state=target_state,
                    ),
                )

            values = {"state": target_state}
            if target_state == "on_call":
                values.update(called_at=fields.Datetime.now(), completed_at=False)
            elif target_state in {"done", "cancel"}:
                values["completed_at"] = fields.Datetime.now()

            record.sudo().write(values)
            if target_state == "on_call":
                record.queue_channel_id.sudo().current_queue_record_id = record
            elif record.queue_channel_id.current_queue_record_id == record:
                record.queue_channel_id.sudo().current_queue_record_id = False
            record.queue_channel_id._screen_notify(
                notification_types[target_state],
                record._get_notification_payload(),
            )
        return True

    def queue_call(self):
        """Call or recall the selected queue records."""
        return self._transition_to("on_call")

    def queue_skip(self):
        """Skip queue records that are currently being called."""
        return self._transition_to("skip")

    def queue_done(self):
        """Complete queue records that are currently being called."""
        return self._transition_to("done")

    def queue_cancel(self):
        """Cancel active, called, or skipped queue records."""
        return self._transition_to("cancel")
