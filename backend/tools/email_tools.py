import imaplib
import email
from email.header import decode_header

# --- CONFIGURATION ---
# Your specific college email address
EMAIL_ACCOUNT = "2023ci_omkarsmoodvi_b@nie.ac.in" 
# Your 16-letter App Password with NO SPACES
APP_PASSWORD = "dzqflbkzwpqgzrti"

def check_unread_emails(max_count=3):
    """
    Connects to Gmail and retrieves the subjects and senders of unread emails.
    Args:
        max_count (int): The maximum number of recent unread emails to retrieve.
    """
    try:
        # Connect to Google's IMAP server securely
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(EMAIL_ACCOUNT, APP_PASSWORD)
        
        # Select the Inbox
        mail.select("inbox")
        
        # Search for UNREAD emails
        status, messages = mail.search(None, "UNREAD")
        email_ids = messages[0].split()
        
        if not email_ids:
            return "Inbox zero. You have no unread emails."
            
        latest_emails = email_ids[-max_count:] 
        email_summaries = []
        
        for e_id in latest_emails:
            # Fetch the email data
            res, msg_data = mail.fetch(e_id, "(RFC822)")
            for response_part in msg_data:
                if isinstance(response_part, tuple):
                    msg = email.message_from_bytes(response_part[1])
                    
                    # Decode the subject cleanly
                    subject, encoding = decode_header(msg["Subject"])[0]
                    if isinstance(subject, bytes):
                        subject = subject.decode(encoding if encoding else "utf-8")
                        
                    # Get Sender
                    sender = msg.get("From")
                    
                    email_summaries.append(f"- From: {sender} | Subject: {subject}")
                    
        # Close connection
        mail.logout()
        
        # Format the final string for Myra's brain
        result_text = f"Found {len(email_ids)} unread emails. Here are the latest {len(latest_emails)}:\n"
        result_text += "\n".join(email_summaries)
        return result_text

    except Exception as e:
        return f"❌ Email Tool Error: Could not retrieve emails. Details: {str(e)}"