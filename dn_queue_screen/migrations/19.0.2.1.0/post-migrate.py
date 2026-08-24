"""Create queue-number sequences for channels installed before 19.0.2.1.0."""

from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {})
    channels = env["queue.screen.channel"].search(
        [("queue_sequence_id", "=", False)],
    )
    for channel in channels:
        highest_number = max(
            channel.queue_record_lines.mapped("queue_number"),
            default=0,
        )
        sequence = env["ir.sequence"].create(
            {
                "name": env._("Queue Screen - %(channel)s", channel=channel.name),
                "implementation": "no_gap",
                "padding": 0,
                "number_next": highest_number + 1,
                "company_id": channel.company_id.id,
            },
        )
        channel.queue_sequence_id = sequence
