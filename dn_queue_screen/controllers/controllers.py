# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request


class TestNewModule(http.Controller):
    @http.route(
        "/test-new-module19", auth="public", type="http", methods=["GET"], csrf=False
    )
    def index(self, **kw):
        return request.render("dn_queue_screen.queue_screen_template")
