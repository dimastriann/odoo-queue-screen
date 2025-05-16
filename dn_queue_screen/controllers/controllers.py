# -*- coding: utf-8 -*-
from odoo import http
from odoo.http import request


class TestNewModule(http.Controller):
    @http.route('/test-new-module18', auth="public", type="http", methods=['POST'], csrf=False)
    def index(self, **kw):
        return "Hello, world"

#     @http.route('/test_new_module/test_new_module/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('test_new_module.listing', {
#             'root': '/test_new_module/test_new_module',
#             'objects': http.request.env['test_new_module.test_new_module'].search([]),
#         })

#     @http.route('/test_new_module/test_new_module/objects/<model("test_new_module.test_new_module"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('test_new_module.object', {
#             'object': obj
#         })
