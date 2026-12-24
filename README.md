# WBS Crush Bot

A Telegram bot for a student project at WBS Studienkolleg. It handled sign-ups in English, German and Persian and sent private notifications about mutual matches and song dedications.

**Project status** · Development has ended. This repository contains the Python bot. The web interface was hosted separately.

## How a student got access

1. A student started a Telegram conversation with `/start`, chose a language and reviewed the participation notice.
2. The bot collected the registration details and saved a pending request in Cloud Firestore.
3. An administrator reviewed the request. On approval, the bot generated a personal access code for the web app and sent it to the student.
4. A returning student could retrieve the same code with `/mycode` instead of registering again.

## How notifications worked

When the web app reported a mutual match, the bot looked up both participants and sent a separate Telegram message to each. For a song dedication, it notified the recipient. The bot used a shared secret to check incoming notification requests.

## Implementation

| Component | Role |
| --- | --- |
| Python and `python-telegram-bot` | Conversation flow, language selection and asynchronous message handlers |
| Firebase Admin SDK and Cloud Firestore | Pending requests, approved users, access codes and configuration |
| Python HTTP server | Health checks and notification requests from the web app |

The conversation handlers and HTTP server are in [bot.py](./bot.py). The two pinned Python dependencies are listed in [requirements.txt](./requirements.txt).

## Privacy and configuration

The bot needed a link between a registration and a Telegram chat to deliver private messages. Keep registration records, chat IDs and access codes out of public examples.

For any future test deployment, use a separate Firebase project with synthetic data. Supply `BOT_TOKEN`, `GOOGLE_APPLICATION_CREDENTIALS_JSON` and a fresh `MATCH_SECRET` through the hosting environment. Review administrator access before connecting the bot to real users.
