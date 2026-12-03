import os
import json
import requests
import feedparser
import re
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from openai import OpenAI
from playwright.sync_api import sync_playwright

TELEGRAM_BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
TELEGRAM_CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]
GROQ_API_KEY = os.environ["GROQ_API_KEY"]
GMAIL_EMAIL = os.environ.get("GMAIL_EMAIL", "")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")

SEEN_FILE = "seen_jobs.json"

PROFILE = {
    "name": "Jonathan Ayodeji Simon",
    "email": "jonathanayodejsimon24@gmail.com",
    "phone": "+234 808 525 2187",
    "portfolio": "https://jonathanva.netlify.app",
    "location": "Bauchi, Nigeria - Remote Worldwide (US/UK/EU time zones)",
    "experience": """
Jonathan Ayodeji Simon
Virtual Assistant & Research Support
Bauchi, Nigeria - Remote Worldwide - US/UK/EU Time Zones
jonathanayodejsimon24@gmail.com - +234 808 525 2187
Portfolio: jonathanva.netlify.app

PROFESSIONAL SUMMARY
Organized and detail-oriented Virtual Assistant helping busy teams turn scattered information into organized results. Portfolio-trained in virtual assistance, research and data, Etsy SEO, and Web3 research. I understand the task, research, organize, review, and deliver clean work on time. Fast learner, reliable communicator, and dependable remote support for international clients.

PORTFOLIO - JONATHANVA.NETLIFY.APP
- E-commerce Inventory Management: Built structured Google Sheets tracker with product, category, price, stock, reorder level and SKU for accurate inventory control.
- Web3 Project Research: Researched Ethereum, Chainlink and other projects - official website, blockchain/network, category and main use in clear comparison sheets.
- Etsy SEO Listing Optimization: Improved titles and keywords for Printable Wedding Planner, Digital Budget Planner and Meal Planner using primary keyword research.

CORE SERVICES
- Virtual Assistance: Email support, calendar scheduling, file organization, Google Workspace tasks
- Research and Data: Online research, lead compilation, data entry, Excel and Google Sheets
- Etsy SEO: Title optimization, keyword research, listing improvement for digital products
- Web3 Research: Project comparison, website and network research in organized sheets

TOOLS
Gmail, Google Calendar, Google Drive, Google Sheets, Microsoft Excel, WhatsApp Business, Zoom, Canva, Notion, Koxios, HTML, JavaScript

WORK PROCESS
01 Understand - 02 Research - 03 Organize - 04 Review - 05 Deliver. Clear process from task to delivery, with accuracy and completeness checked before delivery.

EDUCATION AND LANGUAGES
Anticipating Admission - Abubakar Tafawa Balewa University (ATBU), Bauchi. English - Bilingual / Fluent for international communication.

AVAILABILITY AND RATE
- Remote worldwide from Bauchi, Nigeria - flexible for US, UK and EU hours
- Beginner Rate - Negotiable per hour or per project
- Portfolio samples available: jonathanva.netlify.app
"""
}

def load_seen():
    try:
        with open(SEEN_FILE) as f:
            return set(json.load(f))
    except:
        return set()

def save_seen(seen):
    with open(SEEN_FILE, "w") as f:
        json.dump(list(seen), f)

def is_scam(text):
    text = (text or "").lower()
    bad = ["pay upfront", "training fee", "send money", "crypto investment", "telegram only", "whatsapp only", "pay to apply", "investment opportunity"]
    return any(word in text for word in bad)

def is_va_job(title, description):
    text = (title + " " + (description or "")).lower()
    keywords = [
        "virtual assistant", "va ", "executive assistant", "admin assistant",
        "administrative assistant", "customer support", "remote assistant",
        "personal assistant", "office assistant", "email support", "calendar",
        "administrative", "assistant remote"
    ]
    return any(k in text for k in keywords)

def send_telegram(message):
    try:
        url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": message[:4000]}, timeout=15)
    except Exception as e:
        print("Telegram error:", e)

def extract_emails(text):
    if not text:
        return []
    emails = re.findall(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", text)
    clean = []
    for e in emails:
        e = e.lower()
        if any(bad in e for bad in ["noreply", "no-reply", "donotreply", "example.com", "test.com"]):
            continue
        if e not in clean:
            clean.append(e)
    return clean

def send_application_email(to_email, job, cover_letter):
    if not GMAIL_EMAIL or not GMAIL_APP_PASSWORD:
        return False
    try:
        msg = MIMEMultipart()
        msg["From"] = GMAIL_EMAIL
        msg["To"] = to_email
        msg["Subject"] = f"Application for {job['title']} – {PROFILE['name']}"
        body = f"""Dear Hiring Manager,

{cover_letter}

Best regards,
{PROFILE['name']}
Virtual Assistant & Research Support
{PROFILE['email']}
{PROFILE['phone']}
Portfolio: {PROFILE['portfolio']}
Location: {PROFILE['location']}
"""
        msg.attach(MIMEText(body, "plain"))
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(GMAIL_EMAIL, GMAIL_APP_PASSWORD)
            server.send_message(msg)
        print(f"Email sent to {to_email}")
        return True
    except Exception as e:
        print("Email failed:", e)
        return False

def try_apply_form(url, cover_letter):
    if not url or not url.startswith("http"):
        return False
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(url, timeout=40000, wait_until="domcontentloaded")
            page.wait_for_timeout(3000)

            for selector in ['input[name*="name" i]', 'input[placeholder*="name" i]', 'input[id*="name" i]']:
                try:
                    page.fill(selector, PROFILE["name"], timeout=2000)
                    break
                except:
                    pass

            for selector in ['input[type="email"]', 'input[name*="email" i]', 'input[placeholder*="email" i]']:
                try:
                    page.fill(selector, PROFILE["email"], timeout=2000)
                    break
                except:
                    pass

            for selector in ['textarea', 'input[name*="message" i]', 'input[name*="cover" i]']:
                try:
                    page.fill(selector, cover_letter[:1500], timeout=2000)
                    break
                except:
                    pass

            submitted = False
            for selector in ['button[type="submit"]', 'button:has-text("Apply")', 'button:has-text("Submit")', 'input[type="submit"]']:
                try:
                    page.click(selector, timeout=3000)
                    submitted = True
                    break
                except:
                    pass

            page.wait_for_timeout(4000)
            browser.close()
            return submitted
    except Exception as e:
        print(f"Form apply failed: {e}")
        return False

def generate_proposal(job):
    client = OpenAI(api_key=GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
    prompt = f"""
You are helping Jonathan Ayodeji Simon apply for a remote Virtual Assistant role.
Use only his real background from the CV below. Do not invent experience.

CV:
{PROFILE['experience']}

Job:
Title: {job['title']}
Company: {job['company']}
Description: {(job.get('description') or '')[:1800]}

Give a match score 0-100 and a professional cover letter (160-200 words).
Reply only with valid JSON:
{{"score": 78, "cover_letter": "Dear Hiring Manager, ..."}}
"""
    try:
        resp = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
            temperature=0.3
        )
        data = json.loads(resp.choices[0].message.content)
        return data.get("score", 0), data.get("cover_letter", "")
    except Exception as e:
        print("LLM error:", e)
        return 0, ""

def fetch_jobs():
    jobs = []

    # 1. RemoteOK
    try:
        r = requests.get("https://remoteok.com/api", timeout=25)
        for item in r.json()[1:]:
            title = item.get("position", "")
            desc = item.get("description", "")
            if is_va_job(title, desc):
                jobs.append({
                    "id": f"remoteok-{item.get('id')}",
                    "title": title,
                    "company": item.get("company", "Unknown"),
                    "url": item.get("url") or item.get("apply_url"),
                    "description": desc,
                    "source": "RemoteOK"
                })
    except Exception as e:
        print("RemoteOK error:", e)

    # 2. Remotive
    try:
        r = requests.get("https://remotive.com/api/remote-jobs", timeout=25)
        for item in r.json().get("jobs", [])[:80]:
            title = item.get("title", "")
            desc = item.get("description", "")
            if is_va_job(title, desc):
                jobs.append({
                    "id": f"remotive-{item.get('id')}",
                    "title": title,
                    "company": item.get("company_name", "Unknown"),
                    "url": item.get("url"),
                    "description": desc,
                    "source": "Remotive"
                })
    except Exception as e:
        print("Remotive error:", e)

    # 3. Himalayas
    try:
        r = requests.get("https://himalayas.app/jobs/api/search?keyword=virtual+assistant&limit=30", timeout=25)
        data = r.json()
        items = data.get("jobs") or data.get("data") or []
        for item in items:
            jobs.append({
                "id": f"himalayas-{item.get('id') or item.get('slug')}",
                "title": item.get("title"),
                "company": item.get("companyName") or item.get("company") or "Unknown",
                "url": item.get("applicationLink") or item.get("url"),
                "description": item.get("description") or item.get("excerpt", ""),
                "source": "Himalayas"
            })
    except Exception as e:
        print("Himalayas error:", e)

    # 4. We Work Remotely
    try:
        feed = feedparser.parse("https://weworkremotely.com/categories/remote-customer-support-jobs.rss")
        for entry in feed.entries[:40]:
            title = entry.title
            desc = entry.get("summary", "")
            if is_va_job(title, desc):
                jobs.append({
                    "id": f"wwr-{hash(entry.link)}",
                    "title": title,
                    "company": "We Work Remotely",
                    "url": entry.link,
                    "description": desc,
                    "source": "We Work Remotely"
                })
    except Exception as e:
        print("WWR error:", e)

    # 5. Jobicy
    try:
        r = requests.get("https://jobicy.com/api/v2/remote-jobs?count=50&tag=virtual-assistant", timeout=25)
        for item in r.json().get("jobs", []):
            jobs.append({
                "id": f"jobicy-{item.get('id')}",
                "title": item.get("jobTitle"),
                "company": item.get("companyName", "Unknown"),
                "url": item.get("url"),
                "description": item.get("jobDescription", ""),
                "source": "Jobicy"
            })
    except Exception as e:
        print("Jobicy error:", e)

    # 6. Arbeitnow
    try:
        r = requests.get("https://www.arbeitnow.com/api/job-board-api", timeout=25)
        for item in r.json().get("data", [])[:60]:
            title = item.get("title", "")
            desc = item.get("description", "")
            if is_va_job(title, desc):
                jobs.append({
                    "id": f"arbeitnow-{item.get('slug')}",
                    "title": title,
                    "company": item.get("company_name", "Unknown"),
                    "url": item.get("url"),
                    "description": desc,
                    "source": "Arbeitnow"
                })
    except Exception as e:
        print("Arbeitnow error:", e)

    # 7. The Muse
    try:
        r = requests.get("https://www.themuse.com/api/public/jobs?category=Customer%20Service&page=1", timeout=25)
        for item in r.json().get("results", [])[:40]:
            title = item.get("name", "")
            if is_va_job(title, ""):
                jobs.append({
                    "id": f"muse-{item.get('id')}",
                    "title": title,
                    "company": item.get("company", {}).get("name", "Unknown"),
                    "url": item.get("refs", {}).get("landing_page"),
                    "description": item.get("contents", ""),
                    "source": "The Muse"
                })
    except Exception as e:
        print("The Muse error:", e)

    # 8. Working Nomads (RSS)
    try:
        feed = feedparser.parse("https://www.workingnomads.com/jobsapi/job/_search?q=virtual%20assistant")
        for entry in feed.entries[:30]:
            title = entry.title
            desc = entry.get("summary", "")
            if is_va_job(title, desc):
                jobs.append({
                    "id": f"wn-{hash(entry.link)}",
                    "title": title,
                    "company": "Working Nomads",
                    "url": entry.link,
                    "description": desc,
                    "source": "Working Nomads"
                })
    except Exception as e:
        print("Working Nomads error:", e)

    return jobs

def main():
    seen = load_seen()
    jobs = fetch_jobs()
    print(f"Found {len(jobs)} possible VA-related jobs from multiple sources")

    new_count = 0
    for job in jobs:
        if not job.get("id") or job["id"] in seen:
            continue
        full_text = (job.get("title") or "") + " " + (job.get("description") or "")
        if is_scam(full_text):
            seen.add(job["id"])
            continue

        score, cover = generate_proposal(job)
        print(f"{job['title']} @ {job['company']} → score {score}")

        if score >= 65 and cover:
            emails = extract_emails(full_text)
            email_status = "No email found"
            for em in emails[:2]:
                if send_application_email(em, job, cover):
                    email_status = f"Email sent to {em}"
                    break

            form_success = try_apply_form(job.get("url"), cover)
            form_status = "Form submitted" if form_success else "Form attempt failed"
            status = f"{email_status} | {form_status}"

            msg = (
                f"New VA match ({score}/100)\n"
                f"{job['title']} @ {job['company']}\n"
                f"Source: {job['source']}\n"
                f"Link: {job.get('url')}\n"
                f"Status: {status}\n\n"
                f"Cover letter:\n{cover[:1000]}"
            )
            send_telegram(msg)
            new_count += 1

        seen.add(job["id"])

    save_seen(seen)
    print(f"Finished. New matches processed: {new_count}")

if __name__ == "__main__":
    main()
