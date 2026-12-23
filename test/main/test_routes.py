import unittest

from app import create_app


class MainBlueprintTestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app("config.Test")
        self.client = self.app.test_client()
        self.domain = "http://localhost"

    def test_healthcheck_live(self):
        rv = self.client.get("/healthcheck/live/")
        self.assertEqual(rv.status_code, 200)
        self.assertIn("ok", rv.text)

    def test_trailing_slash_redirects(self):
        rv = self.client.get("/healthcheck/live")
        self.assertEqual(rv.status_code, 308)
        self.assertEqual(rv.location, f"{self.domain}/healthcheck/live/")

    def test_requires_session_key_redirects(self):
        rv = self.client.get(
            f"{self.app.config.get('SERVICE_URL_PREFIX')}/which-military-branch-did-the-person-serve-in/"
        )
        self.assertEqual(rv.status_code, 302)
        self.assertEqual(rv.location, f"{self.app.config.get('SERVICE_URL_PREFIX')}/")

    def test_requires_session_key_does_not_redirect(self):
        rv = self.client.get(f"{self.app.config.get('SERVICE_URL_PREFIX')}/")
        self.assertEqual(rv.status_code, 200)

    def test_homepage(self):
        rv = self.client.get(f"{self.app.config.get('SERVICE_URL_PREFIX')}/")
        self.assertIn(
            '<h1 class="tna-heading-xl">Request a military service record</h1>', rv.text
        )

    def test_homepage_security_policy_allows_form_submissions_and_payment_redirects(
        self,
    ):
        response = self.client.get(f"{self.app.config['SERVICE_URL_PREFIX']}/")
        directives = {
            parts[0]: parts[1:]
            for directive in response.headers["Content-Security-Policy"].split(";")
            if (parts := directive.split())
        }

        self.assertEqual(
            set(directives["form-action"]),
            {
                "'self'",
                "https://www.payments.service.gov.uk",
                "https://card.payments.service.gov.uk",
            },
        )

    def test_army_officer_routing_and_date_of_birth_back_link(self):
        self.app.config["WTF_CSRF_ENABLED"] = False
        prefix = self.app.config["SERVICE_URL_PREFIX"]
        officer_path = f"{prefix}/were-they-a-commissioned-officer/"
        date_of_birth_path = f"{prefix}/what-was-their-date-of-birth/"
        destination = f"{prefix}/we-may-hold-this-record/"

        self.client.get(f"{prefix}/")
        response = self.client.post(
            officer_path,
            data={
                "service_branch": "BRITISH_ARMY",
                "were_they_a_commissioned_officer": "yes",
            },
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, destination)

        response = self.client.get(destination)
        self.assertEqual(response.status_code, 200)
        self.assertIn(f'href="{officer_path}"', response.text)

        response = self.client.post(destination)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, date_of_birth_path)

        response = self.client.get(date_of_birth_path)
        self.assertEqual(response.status_code, 200)
        self.assertIn(f'href="{destination}"', response.text)
