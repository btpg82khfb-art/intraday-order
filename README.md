# Intraday stocks to watch today

Every 10 minutes (market days) GitHub builds a phone page with two lists, both filtered to
stocks Zerodha allows for intraday (MIS):

1. **BSE order wins**: the "Award of Order / Receipt of Order" announcements since the last
   market close, with a Moneycontrol headline (or a news search link) under each stock.
2. **Moneycontrol stocks to watch**: companies named in the latest "Stocks to Watch" article.
   These are found by matching company names, so check the "Named as" text on each card.

Stocks that fail the intraday check sit in a collapsed list at the bottom.

## One-time setup (about 10 minutes, on a laptop)

1. On github.com, create a **new repository** named `intraday-orders`. Choose **Public**
   (free GitHub Pages needs it; it only holds public exchange filings and news links).
2. Click **uploading an existing file** and drag in everything from this folder:
   `fetch.py`, `mc.py`, the `docs` folder and the `.github` folder. Click **Commit changes**.
   If `.github` is hidden on your computer, use **Add file > Create new file**, type
   `.github/workflows/update.yml` as the name and paste in that file's text.
3. **Settings > Pages**: Source = *Deploy from a branch*, Branch = `main`, folder = `/docs`. Save.
4. **Actions** tab > **update** > **Run workflow**. Wait about a minute for the green tick.
5. Open `https://YOUR-USERNAME.github.io/intraday-orders/` on your phone and use
   Share > **Add to Home Screen**.

## If the page shows a red message

Each message names the source that failed (BSE, Zerodha or Moneycontrol). The exchanges and
Moneycontrol sometimes block cloud servers, and a failure in one source never stops the others.
Send the exact message to Claude and it can be fixed. GitHub may also start runs a few minutes late.
