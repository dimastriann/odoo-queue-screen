# -*- coding: utf-8 -*-

from odoo import http, exceptions
from odoo.http import request
from odoo.tools import consteq


class QueueScreen(http.Controller):
    @http.route(
        "/queue-screen/<int:channel_id>/<access_token>", auth="user", type="http"
    )
    def index(self, channel_id, access_token, **kw):
        queue_channel_id = (
            request.env["queue.screen.channel"].browse(channel_id).exists()
        )
        if not consteq(access_token, queue_channel_id.access_token):
            raise exceptions.AccessDenied()
        qcontext = {
            "screen_title": queue_channel_id.name,
            "session_info": {
                **request.env["ir.http"].get_frontend_session_info(),
                **queue_channel_id._get_queue_screen_data(),
            },
        }
        return request.render("dn_queue_screen.queue_screen_index", qcontext)
