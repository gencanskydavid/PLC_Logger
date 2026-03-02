import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import logging
from modules.core import settings

def send_report(subject, body, recipients):
    """Sends an email report if notifications are enabled."""
    if not settings.NOTIFICATIONS_ENABLED:
        logging.info("Notifications are disabled in settings. Skipping email.")
        return False

    # These should ideally be in settings.yaml too, but we'll use placeholders for now
    smtp_server = "smtp.gmail.com"
    smtp_port = 587
    sender_email = "plc-logger-alerts@example.com" # Placeholder
    sender_password = "password" # Placeholder

    try:
        msg = MIMEMultipart()
        msg['From'] = sender_email
        msg['To'] = ", ".join(recipients)
        msg['Subject'] = f"[{settings.MACHINE_NAME}] {subject}"

        msg.attach(MIMEText(body, 'html'))

        with smtplib.SMTP(smtp_server, smtp_port) as server:
            server.starttls()
            # server.login(sender_email, sender_password) # Commented out for safety
            # server.send_message(msg)
            logging.info(f"Email report draft sent to {recipients} (STUBBED)")
            print(f"--- EMAIL REPORT DRAFT: {subject} ---")
            print(body[:500] + "...")
            
        return True
    except Exception as e:
        logging.error(f"Failed to send email: {e}")
        return False

def generate_html_report(analytics_data):
    """Generates a simple HTML table for the email body."""
    if not analytics_data:
        return "<p>No data recorded in the last 8 hours.</p>"

    html = f"<h2>Machine Report: {analytics_data['machine_name']}</h2>"
    html += f"<p>Generated at: {analytics_data['timestamp']}</p>"

    html += "<h3>Error Summary (E03)</h3>"
    if not analytics_data['e03_summary'].empty:
        html += analytics_data['e03_summary'].to_html(index=False, classes='table')
    else:
        html += "<p>No errors detected.</p>"

    html += "<h3>Production Stats (E0/E1)</h3>"
    if not analytics_data['prod_stats'].empty:
        html += analytics_data['prod_stats'].to_html(classes='table')
    else:
        html += "<p>No production events detected.</p>"

    return html
