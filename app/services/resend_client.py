import resend
from griffin.settings import GRIFFIN_RESEND_KEY, GRIFFIN_RESEND_TO


resend.api_key = GRIFFIN_RESEND_KEY


if __name__ == "__main__":
    for recipient in GRIFFIN_RESEND_TO:
        params: resend.Emails.SendParams = {
            "from": "onboarding@resend.dev",
            "to": recipient,
            "subject": "Hello World",
            "html": f"<p>Congrats on sending your <strong>first email</strong>, {recipient}!</p>",
        }
        email: resend.Email = resend.Emails.send(params)
        print(f"E-mail object response: {email}")
