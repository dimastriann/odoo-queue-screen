# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request


class QueueScreen(http.Controller):
    @http.route('/queue-screen', auth="user", type="http")
    def index(self, **kw):
        qcontext = {"session_info": {**request.env["ir.http"].get_frontend_session_info()}}
        return request.render("dn_queue_screen.queue_screen_index", qcontext)
