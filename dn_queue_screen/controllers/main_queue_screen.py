"""Token-protected public route for the queue display application."""

from odoo import exceptions, http
from odoo.http import request
from odoo.tools import consteq


class QueueScreen(http.Controller):
    """Serve one public queue display without granting backend access."""

    def _get_channel_or_raise(self, channel_id, access_token):
        queue_channel = (
            request.env["queue.screen.channel"].sudo().browse(channel_id).exists()
        )
        if (
            not queue_channel
            or not queue_channel.active
            or not access_token
            or not consteq(access_token, queue_channel.access_token)
        ):
            raise exceptions.AccessDenied()
        return queue_channel

    @http.route(
        "/queue-screen/<int:channel_id>/<access_token>",
        auth="public",
        type="http",
        methods=["GET"],
        sitemap=False,
    )
    def index(self, channel_id, access_token, **kw):
        """Render a display after constant-time token verification."""
        queue_channel = self._get_channel_or_raise(channel_id, access_token)
        qcontext = {
            "screen_title": queue_channel.name,
            "session_info": {
                **request.env["ir.http"].get_frontend_session_info(),
                **queue_channel._get_queue_screen_data(),
            },
        }
        return request.render("dn_queue_screen.queue_screen_index", qcontext)

    @http.route(
        "/queue-screen/data/<int:channel_id>/<access_token>",
        auth="public",
        type="jsonrpc",
        methods=["POST"],
    )
    def queue_data(self, channel_id, access_token):
        """Restore authoritative display state after a bus reconnection."""
        queue_channel = self._get_channel_or_raise(channel_id, access_token)
        return queue_channel._get_queue_screen_data()
