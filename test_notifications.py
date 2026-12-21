"""Delivery contract tests. No connections are made or messages sent."""

import os
import unittest
from unittest.mock import patch

from app.dashboards import notifier


class ReminderTests(unittest.TestCase):
    def setUp(self):
        configuration = patch.dict(
            os.environ,
            {
                "HALIM_SMTP_HOST": "smtp.invalid",
                "SYSTEM_EMAIL_PASSWORD": "test-only",
                "HALIM_EMAIL_FROM": "teacher@example.invalid",
                "HALIM_NOTIFICATIONS": "1",
                "HALIM_TEACHER_CODE": "test-code-unrelated",
            },
            clear=True,
        )
        configuration.start()
        self.addCleanup(configuration.stop)

    def test_configuration_and_explicit_consent(self):
        self.assertEqual(notifier.channels(), ["Email"])
        with patch.object(notifier.smtplib, "SMTP_SSL") as connection:
            for address, confirmation in [
                ("broken", True),
                ("a@invalid.test\nBcc: b@example.invalid", True),
                ("guardian@example.invalid", False),
                ("guardian@example.invalid", "yes"),
            ]:
                self.assertIn("error", notifier.notify("Email", address, confirmation))
            os.environ["HALIM_NOTIFICATIONS"] = "0"
            self.assertEqual(notifier.channels(), [])
            self.assertIn(
                "error", notifier.notify("Email", "guardian@example.invalid", True)
            )
            connection.assert_not_called()

    def test_acceptance_never_implies_delivery(self):
        with patch.object(notifier.smtplib, "SMTP_SSL") as connection:
            smtp = connection.return_value.__enter__.return_value
            smtp.send_message.return_value = {}
            result = notifier.notify("Email", "guardian@example.invalid", True)
            self.assertEqual(result, {"accepted": True})
            mail = smtp.send_message.call_args.args[0]
            self.assertEqual(mail.get_content().strip(), notifier.MESSAGE)
            smtp.send_message.side_effect = OSError("secret provider details")
            failed = notifier.notify("Email", "guardian@example.invalid", True)
            self.assertIn("error", failed)
            self.assertNotIn("secret", failed["error"])
