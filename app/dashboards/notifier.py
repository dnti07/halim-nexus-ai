"""Explicit guardian reminders. Never store contacts or report unverified delivery."""

from email.message import EmailMessage
import os
import re
import smtplib
import ssl

MESSAGE = (
    "Halim Nexus classroom update. Please open your guardian report "
    "to review the latest schoolwork and attendance."
)
EMAIL = re.compile(r"[^\s@,;<>]+@[^\s@,;<>]+\.[^\s@,;<>]+")
PHONE = re.compile(r"\+[1-9][0-9]{7,14}")


def channels():
    if os.getenv("HALIM_NOTIFICATIONS") != "1" or not os.getenv("HALIM_TEACHER_CODE"):
        return []
    result = []
    if (
        EMAIL.fullmatch(os.getenv("HALIM_EMAIL_FROM", ""))
        and os.getenv("HALIM_SMTP_HOST")
        and os.getenv("SYSTEM_EMAIL_PASSWORD")
    ):
        result.append("Email")
    if (
        os.getenv("TWILIO_ACCOUNT_SID")
        and os.getenv("TWILIO_AUTH_TOKEN")
        and PHONE.fullmatch(os.getenv("TWILIO_FROM_NUMBER", ""))
    ):
        try:
            from twilio.rest import Client  # optional client installed only for SMS
        except ImportError:
            pass
        else:
            result.append("SMS")
    return result


def notify(channel, recipient, confirmed):
    if confirmed is not True or channel not in channels():
        return {"error": "A configured channel and explicit confirmation are required."}
    if (
        not isinstance(recipient, str)
        or len(recipient) > 254
        or not (EMAIL if channel == "Email" else PHONE).fullmatch(recipient)
    ):
        return {
            "error": "Check the email address or phone number including the country code."
        }
    accepted = False
    try:
        if channel == "Email":
            sender = os.environ["HALIM_EMAIL_FROM"]
            mail = EmailMessage()
            mail["From"], mail["To"] = sender, recipient
            mail["Subject"] = "Halim Nexus · classroom update"
            mail.set_content(MESSAGE)
            with smtplib.SMTP_SSL(
                os.environ["HALIM_SMTP_HOST"],
                465,
                timeout=15,
                context=ssl.create_default_context(),
            ) as transport:
                transport.login(sender, os.environ["SYSTEM_EMAIL_PASSWORD"])
                accepted = not transport.send_message(mail)
        else:
            from twilio.rest import Client
            from twilio.http.http_client import TwilioHttpClient

            transport = Client(
                os.environ["TWILIO_ACCOUNT_SID"],
                os.environ["TWILIO_AUTH_TOKEN"],
                http_client=TwilioHttpClient(timeout=15),
            )
            response = transport.messages.create(
                to=recipient, from_=os.environ["TWILIO_FROM_NUMBER"], body=MESSAGE
            )
            accepted = bool(response.sid) and response.status not in (
                "failed",
                "undelivered",
                "canceled",
            )
    except Exception:
        # A provider exception may contain a credential, contact or raw request.
        # Do not retry automatically if acceptance was ambiguous.
        pass
    if accepted:
        return {"accepted": True}
    return {
        "error": "Acceptance could not be verified. Check the provider before trying again."
    }
