# BookMyShow Ticket Checker

This bot checks BookMyShow for Odyssey in Hyderabad at Allu Cinemas on 27–29 Jul 2026, times 7:45 PM or 11:25 PM, and emails you when booking opens.

## Setup
- Repo Variables:
  - BMS_URL = https://in.bookmyshow.com/movies/hyderabad/the-odyssey/buytickets/ET00504055/20260727
  - THEATER_NAME = Allu cinemas
  - TARGET_DATE = 20260727 (or 20260728, 20260729 — update as needed)
  - TARGET_TIME = 7:45 PM|11:25 PM
- Repo Secrets:
  - EMAIL_ADDRESS = sakshithsunny6@gmail.com
  - EMAIL_PASSWORD = Gmail App Password (requires 2FA)
  - EMAIL_TO = sakshithsunny6@gmail.com

## Resetting
To watch a different show/date/time:
1. Update Variables accordingly.
2. Reset `state.json` to `{"notified": false}`.
3. Commit changes.

## GitHub Actions
1. Add the same values above as GitHub repository secrets/variables.
2. Push the repository to GitHub.
3. Enable the workflow in the Actions tab.
4. The workflow in [.github/workflows/check.yml](.github/workflows/check.yml) runs every 3 minutes.

## Notes
- The cloud workflow will continue running even when your laptop is off.
- If BookMyShow changes API, re-capture via DevTools → Network → XHR → Copy as cURL.
