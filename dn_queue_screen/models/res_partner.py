from odoo import models


class ResPartner(models.Model):
    _inherit = "res.partner"

    def test_bus_notify(self):
        for rec in self:
            rec._bus_send("calendar.alarm", {"id": 1, "name": "Queue 1"})
        return True
