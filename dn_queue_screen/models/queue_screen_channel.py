# -*- coding: utf-8 -*-
from uuid import uuid4
from odoo import models, fields, api


class QueueScreenChannel(models.Model):
    _name = "queue.screen.channel"
    _description = "Queue Screen Channel"

    @api.model
    def _get_default_access_token(self):
        return uuid4().hex[:16]

    name = fields.Char(string="Channel Name", required=True)
    company_id = fields.Many2one(
        comodel_name="res.company", string="Company", default=lambda self: self.env.user.company_id
    )
    access_token = fields.Char(required=True, default=_get_default_access_token)
    active = fields.Boolean(default=True)
    queue_record_lines = fields.One2many(
        comodel_name="queue.screen.record", inverse_name="queue_channel_id", string="Channel Lines"
    )
    responsible_ids = fields.Many2many(
        comodel_name="res.users", string="Responsible", default=lambda self: self.env.user
    )
    with_room = fields.Boolean(default=False)
    queue_prefix = fields.Char(help="Queue Prefix 'Format'", required=True, default="Q", size=2)
    queue_padding = fields.Integer(help="Queue Padding\nExample: Q001", required=True, default=3)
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
    banner_type = fields.Selection(selection=[("image", "Image"), ("video", "Video")], default="image")
    # banner_image_ids = fields.Many2many()
    # banner_video_ids = fields.Many2many()
    banner_position = fields.Selection(selection=[("left", "Left"), ("right", "Right")], default="left")
    # Audio Config
    # with_audio_call = fields.Boolean(default=True)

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
        # return self.queue_record_lines.unlink()
        return

    def _get_queue_screen_data(self):
        return {
            "channel_id": self.id,
            "access_token": self.access_token,
            "background_image": self.background_image,
            "background_color": self.background_color,
            "background_queue_color": self.background_queue_color,
            "queue_font_color": self.queue_font_color,
            "background_header_color": self.background_header_color,
            "header_font_color": self.header_font_color,
            "background_footer_color": self.background_footer_color,
            "footer_font_color": self.footer_font_color,
        }

    def _screen_notify(self, notification_type, message):
        self.ensure_one()
        return self.env["bus.bus"]._sendone(
            self.access_token, f"{self.access_token}-{notification_type}", {
                **message, "queue_type": notification_type
            }
        )
