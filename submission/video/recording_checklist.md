# Demonstration Recording Checklist

Recording is intentionally left to you. It cannot be safely automated from this harness. Use macOS **Command + Shift + 5**.

## Before recording

1. Start the backend:
   ```bash
   cd ai-travel-itinerary-generator
   backend/.venv/bin/python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8010
   ```
2. Start the frontend:
   ```bash
   cd ai-travel-itinerary-generator/frontend
   npm run dev -- --port 5180
   ```
3. Confirm n8n is running:
   ```bash
   docker ps --filter name=travel-n8n-test
   curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:5678/rest/settings
   ```
4. Open these tabs:
   - `http://localhost:5180/plan`
   - `http://localhost:5180/trip/it_82b5dfb0218d` (existing Goa result, as fallback)
   - `http://localhost:5678/workflow/MEbay6fZGP8J3FDb`
   - `http://127.0.0.1:8010/docs`
5. Hide notifications, charge the laptop and set Safari/Chrome to a clean zoom level.

## Recording flow

- Start with Command + Shift + 5 and record the full screen or the Safari window.
- Follow `demo_script.md` exactly.
- During submission, enter the Goa payload live. If the live submission fails, explain the error honestly and use the existing result page; do not fabricate a success.
- In n8n, click **Executions**, then the newest successful webhook execution. For the prepared evidence this is **#19** with request ID `req_9abffb327191`.
- When showing AI, explicitly say “local estimate, no Gemini key configured.”
- When showing email, explicitly say “not configured; HTTP 503; no email sent.”

## Manual screenshots to capture during the same session

See `submission/evidence/README.md`. The highest priority is the full n8n workflow canvas and the successful execution #19 node details.

## After recording

- Save the video outside the project if it is large; the submission folder does not require the recording itself.
- Confirm the video plays and includes both the frontend result and the n8n execution.
- Do not upload the project or video publicly.
