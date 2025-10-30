import resend
from utils.env_var_fallback import get_env_var_with_fallback

resend.api_key = get_env_var_with_fallback(
    secret_name="GRIFFIN_RESEND_KEY", default_value=""
)


if __name__ == "__main__":
    resend_to = get_env_var_with_fallback(
        secret_name="GRIFFIN_RESEND_TO", default_value="[]"
    )
    if isinstance(resend_to, str):
        try:
            import json

            resend_to = json.loads(resend_to)
        except (json.JSONDecodeError, ValueError):
            resend_to = []

    for recipient in resend_to:
        params: resend.Emails.SendParams = {
            "from": "onboarding@resend.dev",
            "to": recipient,
            "subject": "Hello World",
            "html": f"<p>Congrats on sending your <strong>first email</strong>, {recipient}!</p>",
        }
        email: resend.Email = resend.Emails.send(params)
        print(f"E-mail object response: {email}")
