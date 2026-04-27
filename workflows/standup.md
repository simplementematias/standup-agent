# Workflow: Daily Standup Summary

## Objective
Fetch completed tasks from the Google Sheet, summarize them per person using Claude, and post the result to Discord.

## Inputs
- Google Sheet (published CSV) with columns: `Date`, `Person`, `Task`
- Today's date (used to filter rows)

## Steps

1. **Fetch sheet data** — run `tools/fetch_sheet.py`
   - Returns all rows as a list of dicts
   - Filter rows where `Date` matches today

2. **Group by person** — aggregate tasks per person into a list

3. **Summarize with Claude** — call Claude API with the grouped data
   - Model: claude-haiku-4-5-20251001 (fast, cheap for this task)
   - Prompt: Ask Claude to format a standup summary, one section per person
   - Output should be clean, readable Discord message (no markdown tables)

4. **Post to Discord** — run `tools/post_discord.py` with the summary text

## Expected Output (Discord message format)
```
📋 **Daily Standup – 24/4/2026**

**Diego**
• Finished the login API endpoint
• Reviewed PR #42 from Maria

**Maria**
• Started work on the payment webhook
• Fixed the timezone bug in reports
```

## Edge Cases
- No rows for today → post "No standup entries found for today."
- Sheet unreachable → log error, do not post to Discord
- Discord webhook fails → log error with status code

## Notes
- The sheet URL is public (published CSV), no auth required
- Tasks are one per row; a person can have multiple rows in one day
