from flask import Flask, request, render_template
from newsapi import NewsApiClient
import imaplib
import email
import re
from datetime import datetime, timedelta
import urllib.parse
import feedparser
from threading import Timer
import webbrowser
from email.utils import parsedate_to_datetime

app = Flask(__name__)

newsapi = NewsApiClient(api_key='e8aa29476c894f22bbc88b42bdef75f5')

@app.route('/')
def login():
    return render_template('login.html')

@app.route('/dashboard', methods=['POST'])
def dashboard():
    if request.form['username'] == '1' and request.form['password'] == '1':
        return render_template('dashboard.html')
    else:
        return "Invalid credentials"

@app.route('/news')
def get_news():
    search_query = request.args.get('query')
    from_date = datetime.strptime(request.args.get('from'), '%Y-%m-%d').date()
    to_date = datetime.strptime(request.args.get('to'), '%Y-%m-%d').date()

    encoded_search_query = urllib.parse.quote(search_query)
    feed = feedparser.parse(f'https://news.google.com/rss/search?q={encoded_search_query}&hl=en-US&gl=US&ceid=US:en')
    feedparser_results = feed.entries

    filtered_results = []
    for entry in feedparser_results:
        published_date = datetime.strptime(entry.published, '%a, %d %b %Y %H:%M:%S %Z').date()
        if from_date <= published_date <= to_date:
            article = {
                'title': entry.title,
                'description': entry.description,
                'url': entry.link,
                'source': {
                    'name': entry.source
                }
            }
            filtered_results.append(article)
    
    sorted_results = sorted(filtered_results, key=lambda x: datetime.strptime(x['published'], '%a, %d %b %Y %H:%M:%S %Z'), reverse=True)

    return render_template('news.html', articles=sorted_results)

@app.route('/fetch_emails')
def fetch_emails():
    username = 'gauthamsingh296@gmail.com'  # Replace with your email
    password = 'jyrq xvtt xtqg htjj'    # Replace with your app-specific password
    imap_url = 'imap.gmail.com'

    mail = imaplib.IMAP4_SSL(imap_url)
    mail.login(username, password)
    mail.select('inbox')

    today = datetime.now()
    one_day_ago = today - timedelta(days=1)

    since_date = one_day_ago.strftime('%d-%b-%Y')
    before_date = (today + timedelta(days=1)).strftime('%d-%b-%Y')

    status, messages = mail.search(None, f'(SINCE "{since_date}" BEFORE "{before_date}")')

    message_numbers = list(reversed(messages[0].split()))
    fetched_emails = []

    # Phrases to remove
    unwanted_phrases = [
        "Unsubscribe from this Google Alert",
        "Create another Google Alert",
        "Sign in to manage your alerts",
        "https://www.google.com/alerts/manage",
        "https://www.google.com/alerts/remove"
    ]

    for msg_id in message_numbers[:10]:
        status, message_data = mail.fetch(msg_id, '(RFC822)')
        
        for response_part in message_data:
            if isinstance(response_part, tuple):
                email_data = email.message_from_bytes(response_part[1])
                
                date_string = email_data['Date']
                try:
                    email_date = parsedate_to_datetime(date_string).strftime('%b %d, %Y %I:%M %p')
                except (ValueError, TypeError):
                    email_date = 'Date not available'

                for part in email_data.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get('Content-Disposition'))

                    if content_type == 'text/plain' and 'attachment' not in content_disposition:
                        email_text = part.get_payload(decode=True).decode('utf-8')

                        # Remove unwanted phrases and URLs
                        for phrase in unwanted_phrases:
                            email_text = email_text.replace(phrase, "")

                        # Remove any remaining lines with only whitespace or no content
                        email_lines = [line for line in email_text.splitlines() if line.strip()]
                        email_text_cleaned = '\n'.join(email_lines)

                        if not email_text_cleaned.strip():
                            continue
                            
                        email_text_with_breaks = email_text_cleaned.replace('\n', '<br>')
                        
                        email_text_with_links = re.sub(
                            r'(https?://\S+)',
                            r'<a href="\1" target="_blank">Read More</a>',
                            email_text_with_breaks
                        )

                        fetched_emails.append({'content': email_text_with_links, 'date': email_date})

    mail.close()
    mail.logout()

    return render_template('latest_news.html', elength=len(fetched_emails), emails=fetched_emails)

def open_browser():
    """Automatically opens the browser."""
    webbrowser.open_new("http://127.0.0.1:5000")

if __name__ == '__main__':
    Timer(1, open_browser).start()
    app.run(debug=True)