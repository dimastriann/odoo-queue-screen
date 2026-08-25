"""Create and link queue entries for paid Point of Sale orders."""

from psycopg2.errors import UniqueViolation

from odoo import SUPERUSER_ID, api, fields, models


class PosOrder(models.Model):
    _inherit = "pos.order"

    queue_record_id = fields.Many2one(
        comodel_name="queue.screen.record",
        string="Queue Entry",
        readonly=True,
        compute="_compute_queue_record_id",
        compute_sudo=True,
    )
    queue_number = fields.Integer(
        string="Queue Number",
        compute="_compute_queue_record_id",
        compute_sudo=True,
    )
    queue_name = fields.Char(
        string="Queue Ticket",
        compute="_compute_queue_record_id",
        compute_sudo=True,
    )

    @api.depends("state")
    def _compute_queue_record_id(self):
        queues = (
            self.env["queue.screen.record"]
            .sudo()
            .search(
                [("pos_order_id", "in", self.ids)],
            )
        )
        queues_by_order = {queue.pos_order_id.id: queue for queue in queues}
        for order in self:
            queue = queues_by_order.get(order.id)
            order.queue_record_id = queue
            order.queue_number = queue.queue_number if queue else 0
            order.queue_name = queue.name if queue else False

    def action_pos_order_paid(self):
        result = super().action_pos_order_paid()
        self._ensure_queue_record()
        return result

    def _ensure_queue_record(self):
        """Create at most one queue entry for each eligible paid order."""
        QueueRecord = self.env["queue.screen.record"].with_user(SUPERUSER_ID)
        created_or_existing = QueueRecord
        for order in self:
            config = order.config_id.with_user(SUPERUSER_ID)
            if (
                order.state not in {"paid", "done"}
                or not config.queue_screen_enabled
                or order.is_refund
                or order.amount_total < 0
            ):
                continue

            queue_record = QueueRecord.search(
                [("pos_order_id", "=", order.id)],
                limit=1,
            )
            if not queue_record:
                try:
                    with self.env.cr.savepoint():
                        queue_record = QueueRecord.with_company(
                            order.company_id,
                        ).create(
                            {
                                "queue_channel_id": config.queue_channel_id.id,
                                "pos_order_id": order.id,
                            },
                        )
                except UniqueViolation:
                    queue_record = QueueRecord.search(
                        [("pos_order_id", "=", order.id)],
                        limit=1,
                    )
            created_or_existing |= queue_record
        return created_or_existing


class QueueScreenRecord(models.Model):
    _inherit = "queue.screen.record"

    pos_order_id = fields.Many2one(
        comodel_name="pos.order",
        string="Point of Sale Order",
        readonly=True,
        copy=False,
        check_company=True,
        index=True,
        ondelete="restrict",
    )
    pos_reference = fields.Char(
        string="POS Receipt",
        related="pos_order_id.pos_reference",
        groups="dn_queue_screen_pos.group_queue_screen_pos_operator",
    )
    pos_customer_id = fields.Many2one(
        comodel_name="res.partner",
        string="Customer",
        related="pos_order_id.partner_id",
        groups="dn_queue_screen_pos.group_queue_screen_pos_operator",
    )
    pos_currency_id = fields.Many2one(
        comodel_name="res.currency",
        related="pos_order_id.currency_id",
        groups="dn_queue_screen_pos.group_queue_screen_pos_operator",
    )
    pos_amount_total = fields.Monetary(
        string="Order Total",
        related="pos_order_id.amount_total",
        currency_field="pos_currency_id",
        groups="dn_queue_screen_pos.group_queue_screen_pos_operator",
    )

    _unique_pos_order = models.Constraint(
        "UNIQUE(pos_order_id)",
        "A Point of Sale order can only have one queue entry.",
    )
