🛡️ Ransomware Victim Alert Bot 🚀

This Python bot monitors recent ransomware victims from the [ransomware.live](https://ransomware.live) API and sends alerts to a Discord channel via webhook.

🔧Features:

- Polls the ransomware API periodically.
- Sends new victim alerts to Discord.
- Skips previously seen victims (stored in `seen_ids.json`).
- Includes a health check endpoint via Flask (for Render, Replit, etc.).

PEACE!