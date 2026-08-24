"""HTTP tests for token-protected public queue screens."""

from odoo.tests import HttpCase, tagged


@tagged("post_install", "-at_install")
class TestQueueScreenController(HttpCase):
    """Verify public screen access without exposing invalid channels."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        operator = cls.env.ref("base.user_admin")
        cls.channel = (
            cls.env["queue.screen.channel"]
            .with_user(operator)
            .create(
                {
                    "name": "Public Clinic Screen",
                    "responsible_ids": [(6, 0, [operator.id])],
                },
            )
        )

    def test_valid_token_opens_public_screen(self):
        response = self.url_open(self.channel._get_channel_url())

        self.assertEqual(response.status_code, 200)
        self.assertIn("Public Clinic Screen", response.text)
        self.assertIn('name="queue-screen-session"', response.text)
        self.assertIn(
            "/dn_queue_screen/static/src/queue/queue_bootstrap.js",
            response.text,
        )
        self.assertNotIn("var odoo =", response.text)

    def test_invalid_token_is_rejected(self):
        response = self.url_open(f"/queue-screen/{self.channel.id}/invalid-token")

        self.assertEqual(response.status_code, 403)

    def test_inactive_channel_is_rejected(self):
        self.channel.active = False

        response = self.url_open(self.channel._get_channel_url())

        self.assertEqual(response.status_code, 403)

    def test_missing_channel_is_rejected(self):
        response = self.url_open("/queue-screen/999999999/missing-channel")

        self.assertEqual(response.status_code, 403)

    def test_regenerated_token_revokes_previous_url(self):
        previous_url = self.channel._get_channel_url()
        self.channel.action_regenerate_access_token()

        rejected_response = self.url_open(previous_url)
        accepted_response = self.url_open(self.channel._get_channel_url())

        self.assertEqual(rejected_response.status_code, 403)
        self.assertEqual(accepted_response.status_code, 200)

    def test_data_route_restores_authoritative_state(self):
        data = self.make_jsonrpc_request(
            f"/queue-screen/data/{self.channel.id}/{self.channel.access_token}",
            {},
        )

        self.assertEqual(data["channel_id"], self.channel.id)
        self.assertEqual(data["queue_list"], [])
        self.assertEqual(data["active_queue"], {})
