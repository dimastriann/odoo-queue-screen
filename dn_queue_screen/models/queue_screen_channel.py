"""Queue display channel configuration and operator actions."""

from uuid import uuid4

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class QueueScreenChannel(models.Model):
    """Configure an independent queue flow and its display token."""

    _name = "queue.screen.channel"
    _description = "Queue Screen Channel"

    _queue_padding_range = models.Constraint(
        "CHECK(queue_padding BETWEEN 1 AND 10)",
        "Queue padding must be between 1 and 10.",
    )
    _queue_history_limit_range = models.Constraint(
        "CHECK(queue_history_limit BETWEEN 1 AND 20)",
        "Queue history limit must be between 1 and 20.",
    )

    @api.model
    def _get_default_access_token(self):
        return uuid4().hex

    name = fields.Char(string="Channel Name", required=True)
    company_id = fields.Many2one(
        comodel_name="res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    access_token = fields.Char(
        required=True,
        default=lambda self: self._get_default_access_token(),
        copy=False,
        readonly=True,
    )
    queue_sequence_id = fields.Many2one(
        comodel_name="ir.sequence",
        string="Queue Number Sequence",
        readonly=True,
        copy=False,
        ondelete="restrict",
    )
    active = fields.Boolean(default=True)
    queue_record_lines = fields.One2many(
        comodel_name="queue.screen.record",
        inverse_name="queue_channel_id",
        string="Channel Lines",
    )
    current_queue_record_id = fields.Many2one(
        comodel_name="queue.screen.record",
        readonly=True,
        copy=False,
        ondelete="set null",
    )
    responsible_ids = fields.Many2many(
        comodel_name="res.users",
        default=lambda self: self.env.user,
        required=True,
    )
    with_room = fields.Boolean(default=False)
    queue_prefix = fields.Char(
        help="Queue Prefix 'Format'",
        required=True,
        default="Q",
        size=2,
    )
    queue_padding = fields.Integer(
        help="Queue Padding\nExample: Q001",
        required=True,
        default=3,
    )
    queue_history_limit = fields.Integer(
        default=7,
        required=True,
        help="Maximum number of recent calls restored on the display.",
    )
    # UI Config
    background_image = fields.Image()
    background_color = fields.Char(default="#ffffff")
    background_queue_color = fields.Char(default="#ffffff")
    queue_font_color = fields.Char(default="#000000")
    background_header_color = fields.Char(default="#000000")
    header_font_color = fields.Char(default="#ffffff")
    background_footer_color = fields.Char(default="#000000")
    footer_font_color = fields.Char(default="#ffffff")
    with_banner = fields.Boolean(default=True)
    banner_type = fields.Selection(
        selection=[("image", "Image"), ("video", "Video")],
        default="image",
    )
    # banner_image_ids = fields.Many2many()
    # banner_video_ids = fields.Many2many()
    banner_position = fields.Selection(
        selection=[("left", "Left"), ("right", "Right")],
        default="left",
    )
    # Audio Config
    # with_audio_call = fields.Boolean(default=True)

    @api.model_create_multi
    def create(self, vals_list):
        """Create an independent, concurrency-safe number sequence per channel."""
        prepared_vals_list = []
        for vals in vals_list:
            prepared_vals = dict(vals)
            if not self.env.su or not prepared_vals.get("queue_sequence_id"):
                company_id = prepared_vals.get("company_id") or self.env.company.id
                sequence = self.env["ir.sequence"].sudo().create(
                    {
                        "name": self.env._(
                            "Queue Screen - %(channel)s",
                            channel=prepared_vals.get("name") or self.env._("New"),
                        ),
                        "implementation": "no_gap",
                        "padding": 0,
                        "company_id": company_id,
                    },
                )
                prepared_vals["queue_sequence_id"] = sequence.id
            prepared_vals_list.append(prepared_vals)
        return super().create(prepared_vals_list)

    def write(self, vals):
        if "queue_sequence_id" in vals and not self.env.su:
            raise AccessError(
                self.env._("Queue number sequences cannot be reassigned manually."),
            )
        result = super().write(vals)
        if {"name", "company_id"}.intersection(vals):
            for channel in self:
                channel.queue_sequence_id.sudo().write(
                    {
                        "name": self.env._(
                            "Queue Screen - %(channel)s",
                            channel=channel.name,
                        ),
                        "company_id": channel.company_id.id,
                    },
                )
        return result

    def unlink(self):
        sequences = self.queue_sequence_id.sudo()
        result = super().unlink()
        sequences.unlink()
        return result

    def _next_queue_number(self):
        """Return the next number from this channel's private sequence."""
        self.ensure_one()
        self._check_responsible_user()
        return int(self.queue_sequence_id.sudo().next_by_id())

    def action_open_queue_screen(self):
        self.ensure_one()
        return {
            "type": "ir.actions.act_url",
            "target": "new",
            "url": self._get_channel_url(),
        }

    def _get_channel_url(self):
        return f"/queue-screen/{self.id}/{self.access_token}"

    def action_clean_queue(self):
        """Delete all records in each selected channel and reset its display."""
        for channel in self:
            channel._check_responsible_user()
            channel.current_queue_record_id = False
            channel.queue_record_lines.unlink()
            channel._screen_notify("queue_reset", {})
        return True

    def action_call_next(self):
        """Call the oldest waiting entry that can be locked in each channel."""
        QueueRecord = self.env["queue.screen.record"]
        for channel in self:
            channel._check_responsible_user()
            candidates = QueueRecord.search(
                [
                    ("queue_channel_id", "=", channel.id),
                    ("state", "=", "in_queue"),
                ],
                order="create_date, id",
            )
            next_queue = QueueRecord
            while candidates and not next_queue:
                locked_queue = candidates.try_lock_for_update(limit=1)
                if not locked_queue:
                    break
                locked_queue.invalidate_recordset(["state"])
                if locked_queue.state == "in_queue":
                    next_queue = locked_queue
                else:
                    candidates -= locked_queue
            if not next_queue:
                raise UserError(
                    self.env._(
                        "No customers are waiting in queue channel %(channel)s.",
                        channel=channel.display_name,
                    ),
                )
            next_queue.queue_call()
        return True

    def action_regenerate_access_token(self):
        """Revoke each selected channel's current display token."""
        for channel in self:
            channel._check_responsible_user()
            channel.access_token = self._get_default_access_token()
        return True

    def _check_responsible_user(self):
        if self.env.user.has_group("dn_queue_screen.group_queue_screen_manager"):
            return True
        operator_id = self.env.uid
        unauthorized_channels = self.filtered(
            lambda channel: operator_id not in channel.sudo().responsible_ids.ids,
        )
        if unauthorized_channels:
            raise AccessError(
                self.env._(
                    "You are not responsible for the following queue channels: %(channels)s",
                    channels=", ".join(unauthorized_channels.mapped("display_name")),
                ),
            )
        return True

    @api.constrains("company_id", "responsible_ids")
    def _check_responsible_companies(self):
        for channel in self:
            invalid_users = channel.responsible_ids.filtered(
                lambda user, company=channel.company_id: (
                    company not in user.company_ids
                ),
            )
            if invalid_users:
                raise ValidationError(
                    self.env._(
                        "The following responsible users do not have access to "
                        "company %(company)s: %(users)s",
                        company=channel.company_id.display_name,
                        users=", ".join(invalid_users.mapped("display_name")),
                    ),
                )

    def _get_queue_screen_data(self):
        """Return JSON-safe configuration and current display state."""
        self.ensure_one()
        recent_records = self.env["queue.screen.record"].search(
            [
                ("queue_channel_id", "=", self.id),
                ("state", "in", ["on_call", "skip"]),
            ],
            order="called_at desc, id desc",
            limit=self.queue_history_limit,
        )
        active_record = self.current_queue_record_id.filtered(
            lambda record: (
                record.state == "on_call" and record.queue_channel_id == self
            ),
        )
        return {
            "channel_id": self.id,
            "access_token": self.access_token,
            "background_color": self.background_color,
            "background_queue_color": self.background_queue_color,
            "queue_font_color": self.queue_font_color,
            "background_header_color": self.background_header_color,
            "header_font_color": self.header_font_color,
            "background_footer_color": self.background_footer_color,
            "footer_font_color": self.footer_font_color,
            "channel_name": self.name,
            "company_name": self.company_id.name,
            "with_room": self.with_room,
            "queue_history_limit": self.queue_history_limit,
            "queue_list": [
                record._get_notification_payload() for record in recent_records
            ],
            "active_queue": (
                active_record._get_notification_payload() if active_record else {}
            ),
        }

    def _screen_notify(self, notification_type, message):
        self.ensure_one()
        return self.env["bus.bus"]._sendone(
            self.access_token,
            f"{self.access_token}-{notification_type}",
            {
                **message,
                "queue_type": notification_type,
            },
        )
