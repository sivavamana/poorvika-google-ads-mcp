# Google Ads MCP Server for Claude.ai

MCP (Model Context Protocol) server that connects Claude.ai to Google Ads API for campaign management and analytics.

## Features

### Campaign Management
- ✅ List all campaigns with status and metrics
- ✅ Search campaigns by name
- ✅ Pause/Resume campaigns
- ✅ Update campaign budgets

### Analytics & Reporting
- ✅ Campaign performance insights
- ✅ Account-level summary
- ✅ Daily performance reports
- ✅ Ad group metrics

### Ad Operations
- ✅ View ad groups by campaign
- ✅ Performance metrics by ad group

## Quick Start

### 1. Deploy to Railway

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new)

1. Click "Deploy on Railway"
2. Connect your GitHub account (or deploy from this repo)
3. Add environment variables (see below)
4. Deploy!

### 2. Required Environment Variables

In Railway dashboard, add these variables:

```
GOOGLE_ADS_DEVELOPER_TOKEN=your_developer_token
GOOGLE_ADS_CLIENT_ID=your_client_id.apps.googleusercontent.com
GOOGLE_ADS_CLIENT_SECRET=GOCSPX-your_client_secret
GOOGLE_ADS_REFRESH_TOKEN=your_refresh_token
GOOGLE_ADS_LOGIN_CUSTOMER_ID=1234567890
```

**Important:** 
- `LOGIN_CUSTOMER_ID` should be your MCC (Manager Account) ID
- Format: 10 digits, NO dashes (e.g., `1588150878` not `158-815-0878`)

### 3. Get Your Railway URL

After deployment, Railway will provide a URL like:
```
https://your-app-name.up.railway.app
```

Save this URL - you'll need it to connect to Claude.ai!

### 4. Connect to Claude.ai

1. Go to https://claude.ai
2. Click Settings → Integrations
3. Click "Add Custom MCP Server"
4. Enter:
   - **Name:** `Google Ads`
   - **URL:** `https://your-app-name.up.railway.app/mcp`
5. Save and test!

## Available Tools

### Campaign Management

**get_campaigns**
```json
{
  "customer_id": "4282180022",
  "status": "ENABLED"
}
```

**search_campaign_by_name**
```json
{
  "customer_id": "4282180022",
  "campaign_name": "Mobile"
}
```

**pause_campaign / resume_campaign**
```json
{
  "customer_id": "4282180022",
  "campaign_id": "123456789"
}
```

**update_campaign_budget**
```json
{
  "customer_id": "4282180022",
  "campaign_id": "123456789",
  "budget_micros": 5000000
}
```
*Note: 1000000 micros = 1 INR*

### Analytics

**get_campaign_insights**
```json
{
  "customer_id": "4282180022",
  "campaign_id": "123456789",
  "date_range": "LAST_30_DAYS"
}
```

**get_account_insights**
```json
{
  "customer_id": "4282180022",
  "date_range": "THIS_MONTH"
}
```

**get_daily_report**
```json
{
  "customer_id": "4282180022",
  "days": 7
}
```

**get_ad_groups**
```json
{
  "customer_id": "4282180022",
  "campaign_id": "123456789"
}
```

## Example Claude Queries

Once connected, you can ask Claude things like:

- "Show me all my active Google Ads campaigns"
- "What's the performance of campaign ID 123456789?"
- "Pause the campaign named 'Summer Sale Mobile'"
- "Update the budget for campaign 123456789 to 5000 INR per day"
- "Give me a daily performance breakdown for the last week"
- "What are my top performing campaigns this month?"

## Customer ID Format

**Regular Account ID:** Use without dashes
- Example: `4282180022` (from 428-218-0022)

**MCC/Manager Account ID:** Use without dashes for login_customer_id
- Example: `1588150878` (from 158-815-0878)

## Troubleshooting

### "Invalid customer ID" error
- Make sure customer_id has no dashes: `4282180022` not `428-218-0022`

### "Authentication failed" error
- Check that all 5 environment variables are set correctly
- Verify your refresh token hasn't expired
- Ensure LOGIN_CUSTOMER_ID is your MCC ID

### "Campaign not found" error
- Verify the campaign ID exists
- Check you're using the correct customer_id

### "Permission denied" error
- Ensure your MCC account has access to the customer account
- Check that your Developer Token has proper access level

## Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your credentials

# Run server
python server.py
```

Server will start at: http://localhost:8080

## Tech Stack

- **Framework:** FastAPI (async Python web framework)
- **API Client:** google-ads-python (official Google Ads API library)
- **Protocol:** MCP (Model Context Protocol) via SSE
- **Deployment:** Railway (PaaS)

## Support

For issues or questions:
1. Check Railway logs for errors
2. Verify environment variables are set
3. Test the `/health` endpoint: `https://your-app.up.railway.app/health`

## License

MIT License - Free to use and modify
