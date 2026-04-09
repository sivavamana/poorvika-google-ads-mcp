"""
Google Ads MCP Server
Provides Claude.ai access to Google Ads API operations via MCP protocol
"""

import os
import json
import asyncio
from typing import Any, Dict, List, Optional
from datetime import datetime, timedelta
from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException

# Initialize FastAPI
app = FastAPI(title="Google Ads MCP Server")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Google Ads client
def get_google_ads_client():
    """Initialize Google Ads API client with credentials from environment"""
    credentials = {
        "developer_token": os.getenv("GOOGLE_ADS_DEVELOPER_TOKEN"),
        "client_id": os.getenv("GOOGLE_ADS_CLIENT_ID"),
        "client_secret": os.getenv("GOOGLE_ADS_CLIENT_SECRET"),
        "refresh_token": os.getenv("GOOGLE_ADS_REFRESH_TOKEN"),
        "login_customer_id": os.getenv("GOOGLE_ADS_LOGIN_CUSTOMER_ID"),
        "use_proto_plus": True
    }
    
    return GoogleAdsClient.load_from_dict(credentials)

# MCP Tool Definitions
TOOLS = [
    {
        "name": "get_campaigns",
        "description": "List all campaigns in the Google Ads account with their status, budget, and basic metrics",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Google Ads customer ID (10 digits, no dashes)"
                },
                "status": {
                    "type": "string",
                    "description": "Filter by campaign status: ENABLED, PAUSED, REMOVED, or ALL",
                    "enum": ["ENABLED", "PAUSED", "REMOVED", "ALL"]
                }
            },
            "required": ["customer_id"]
        }
    },
    {
        "name": "get_campaign_insights",
        "description": "Get detailed performance metrics for a specific campaign including impressions, clicks, cost, conversions",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Google Ads customer ID"
                },
                "campaign_id": {
                    "type": "string",
                    "description": "Campaign ID to get insights for"
                },
                "date_range": {
                    "type": "string",
                    "description": "Date range for metrics: LAST_7_DAYS, LAST_30_DAYS, THIS_MONTH, LAST_MONTH",
                    "enum": ["LAST_7_DAYS", "LAST_30_DAYS", "THIS_MONTH", "LAST_MONTH"]
                }
            },
            "required": ["customer_id", "campaign_id"]
        }
    },
    {
        "name": "search_campaign_by_name",
        "description": "Search for campaigns by name (supports partial matching)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Google Ads customer ID"
                },
                "campaign_name": {
                    "type": "string",
                    "description": "Campaign name or partial name to search for"
                }
            },
            "required": ["customer_id", "campaign_name"]
        }
    },
    {
        "name": "get_account_insights",
        "description": "Get account-level performance summary with total spend, clicks, impressions, conversions",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Google Ads customer ID"
                },
                "date_range": {
                    "type": "string",
                    "description": "Date range for metrics",
                    "enum": ["LAST_7_DAYS", "LAST_30_DAYS", "THIS_MONTH", "LAST_MONTH"]
                }
            },
            "required": ["customer_id"]
        }
    },
    {
        "name": "pause_campaign",
        "description": "Pause a running campaign",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Google Ads customer ID"
                },
                "campaign_id": {
                    "type": "string",
                    "description": "Campaign ID to pause"
                }
            },
            "required": ["customer_id", "campaign_id"]
        }
    },
    {
        "name": "resume_campaign",
        "description": "Resume a paused campaign",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Google Ads customer ID"
                },
                "campaign_id": {
                    "type": "string",
                    "description": "Campaign ID to resume"
                }
            },
            "required": ["customer_id", "campaign_id"]
        }
    },
    {
        "name": "update_campaign_budget",
        "description": "Update the daily budget for a campaign (amount in micros: 1000000 micros = 1 INR)",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Google Ads customer ID"
                },
                "campaign_id": {
                    "type": "string",
                    "description": "Campaign ID to update"
                },
                "budget_micros": {
                    "type": "integer",
                    "description": "New daily budget in micros (1000000 micros = 1 INR)"
                }
            },
            "required": ["customer_id", "campaign_id", "budget_micros"]
        }
    },
    {
        "name": "get_ad_groups",
        "description": "List all ad groups in a campaign",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Google Ads customer ID"
                },
                "campaign_id": {
                    "type": "string",
                    "description": "Campaign ID to get ad groups from"
                }
            },
            "required": ["customer_id", "campaign_id"]
        }
    },
    {
        "name": "get_daily_report",
        "description": "Get daily performance breakdown for the last N days",
        "inputSchema": {
            "type": "object",
            "properties": {
                "customer_id": {
                    "type": "string",
                    "description": "Google Ads customer ID"
                },
                "days": {
                    "type": "integer",
                    "description": "Number of days to include (default: 7)",
                    "default": 7
                }
            },
            "required": ["customer_id"]
        }
    }
]

# Tool Implementation Functions
async def get_campaigns_impl(customer_id: str, status: str = "ALL") -> Dict[str, Any]:
    """Get list of campaigns"""
    try:
        client = get_google_ads_client()
        ga_service = client.get_service("GoogleAdsService")
        
        query = """
            SELECT
                campaign.id,
                campaign.name,
                campaign.status,
                campaign.advertising_channel_type,
                campaign_budget.amount_micros,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros
            FROM campaign
            WHERE segments.date DURING LAST_30_DAYS
        """
        
        if status != "ALL":
            query += f" AND campaign.status = '{status}'"
        
        response = ga_service.search_stream(customer_id=customer_id, query=query)
        
        campaigns = []
        for batch in response:
            for row in batch.results:
                campaigns.append({
                    "id": row.campaign.id,
                    "name": row.campaign.name,
                    "status": row.campaign.status.name,
                    "type": row.campaign.advertising_channel_type.name,
                    "budget_micros": row.campaign_budget.amount_micros,
                    "budget_inr": row.campaign_budget.amount_micros / 1000000,
                    "impressions": row.metrics.impressions,
                    "clicks": row.metrics.clicks,
                    "cost_micros": row.metrics.cost_micros,
                    "cost_inr": row.metrics.cost_micros / 1000000
                })
        
        return {"success": True, "campaigns": campaigns, "count": len(campaigns)}
        
    except GoogleAdsException as ex:
        return {"success": False, "error": str(ex)}

async def get_campaign_insights_impl(customer_id: str, campaign_id: str, date_range: str = "LAST_30_DAYS") -> Dict[str, Any]:
    """Get detailed campaign performance"""
    try:
        client = get_google_ads_client()
        ga_service = client.get_service("GoogleAdsService")
        
        query = f"""
            SELECT
                campaign.id,
                campaign.name,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros,
                metrics.conversions,
                metrics.conversions_value,
                metrics.ctr,
                metrics.average_cpc,
                metrics.average_cpm,
                metrics.cost_per_conversion
            FROM campaign
            WHERE campaign.id = {campaign_id}
              AND segments.date DURING {date_range}
        """
        
        response = ga_service.search(customer_id=customer_id, query=query)
        
        for row in response:
            return {
                "success": True,
                "campaign_id": row.campaign.id,
                "campaign_name": row.campaign.name,
                "impressions": row.metrics.impressions,
                "clicks": row.metrics.clicks,
                "cost_inr": row.metrics.cost_micros / 1000000,
                "conversions": row.metrics.conversions,
                "conversion_value": row.metrics.conversions_value,
                "ctr": round(row.metrics.ctr * 100, 2),
                "avg_cpc_inr": row.metrics.average_cpc / 1000000,
                "avg_cpm_inr": row.metrics.average_cpm / 1000000,
                "cost_per_conversion_inr": row.metrics.cost_per_conversion / 1000000 if row.metrics.cost_per_conversion else 0
            }
        
        return {"success": False, "error": "Campaign not found"}
        
    except GoogleAdsException as ex:
        return {"success": False, "error": str(ex)}

async def search_campaign_by_name_impl(customer_id: str, campaign_name: str) -> Dict[str, Any]:
    """Search campaigns by name"""
    try:
        client = get_google_ads_client()
        ga_service = client.get_service("GoogleAdsService")
        
        query = f"""
            SELECT
                campaign.id,
                campaign.name,
                campaign.status,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros
            FROM campaign
            WHERE campaign.name LIKE '%{campaign_name}%'
              AND segments.date DURING LAST_30_DAYS
        """
        
        response = ga_service.search(customer_id=customer_id, query=query)
        
        campaigns = []
        for row in response:
            campaigns.append({
                "id": row.campaign.id,
                "name": row.campaign.name,
                "status": row.campaign.status.name,
                "impressions": row.metrics.impressions,
                "clicks": row.metrics.clicks,
                "cost_inr": row.metrics.cost_micros / 1000000
            })
        
        return {"success": True, "campaigns": campaigns, "count": len(campaigns)}
        
    except GoogleAdsException as ex:
        return {"success": False, "error": str(ex)}

async def get_account_insights_impl(customer_id: str, date_range: str = "LAST_30_DAYS") -> Dict[str, Any]:
    """Get account-level performance summary"""
    try:
        client = get_google_ads_client()
        ga_service = client.get_service("GoogleAdsService")
        
        query = f"""
            SELECT
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros,
                metrics.conversions,
                metrics.conversions_value,
                metrics.ctr,
                metrics.average_cpc
            FROM customer
            WHERE segments.date DURING {date_range}
        """
        
        response = ga_service.search(customer_id=customer_id, query=query)
        
        for row in response:
            return {
                "success": True,
                "customer_id": customer_id,
                "date_range": date_range,
                "impressions": row.metrics.impressions,
                "clicks": row.metrics.clicks,
                "cost_inr": row.metrics.cost_micros / 1000000,
                "conversions": row.metrics.conversions,
                "conversion_value": row.metrics.conversions_value,
                "ctr": round(row.metrics.ctr * 100, 2),
                "avg_cpc_inr": row.metrics.average_cpc / 1000000
            }
        
        return {"success": False, "error": "No data found"}
        
    except GoogleAdsException as ex:
        return {"success": False, "error": str(ex)}

async def pause_campaign_impl(customer_id: str, campaign_id: str) -> Dict[str, Any]:
    """Pause a campaign"""
    try:
        client = get_google_ads_client()
        campaign_service = client.get_service("CampaignService")
        
        campaign_operation = client.get_type("CampaignOperation")
        campaign = campaign_operation.update
        campaign.resource_name = campaign_service.campaign_path(customer_id, campaign_id)
        campaign.status = client.enums.CampaignStatusEnum.PAUSED
        
        client.get_service("GoogleAdsFieldService")
        campaign_operation.update_mask = client.get_type("FieldMask")
        campaign_operation.update_mask.paths.append("status")
        
        response = campaign_service.mutate_campaigns(
            customer_id=customer_id, operations=[campaign_operation]
        )
        
        return {"success": True, "campaign_id": campaign_id, "status": "PAUSED"}
        
    except GoogleAdsException as ex:
        return {"success": False, "error": str(ex)}

async def resume_campaign_impl(customer_id: str, campaign_id: str) -> Dict[str, Any]:
    """Resume a paused campaign"""
    try:
        client = get_google_ads_client()
        campaign_service = client.get_service("CampaignService")
        
        campaign_operation = client.get_type("CampaignOperation")
        campaign = campaign_operation.update
        campaign.resource_name = campaign_service.campaign_path(customer_id, campaign_id)
        campaign.status = client.enums.CampaignStatusEnum.ENABLED
        
        campaign_operation.update_mask = client.get_type("FieldMask")
        campaign_operation.update_mask.paths.append("status")
        
        response = campaign_service.mutate_campaigns(
            customer_id=customer_id, operations=[campaign_operation]
        )
        
        return {"success": True, "campaign_id": campaign_id, "status": "ENABLED"}
        
    except GoogleAdsException as ex:
        return {"success": False, "error": str(ex)}

async def update_campaign_budget_impl(customer_id: str, campaign_id: str, budget_micros: int) -> Dict[str, Any]:
    """Update campaign budget"""
    try:
        client = get_google_ads_client()
        
        # First, get the campaign's budget ID
        ga_service = client.get_service("GoogleAdsService")
        query = f"""
            SELECT campaign.id, campaign_budget.id
            FROM campaign
            WHERE campaign.id = {campaign_id}
        """
        
        response = ga_service.search(customer_id=customer_id, query=query)
        budget_id = None
        for row in response:
            budget_id = row.campaign_budget.id
            break
        
        if not budget_id:
            return {"success": False, "error": "Campaign budget not found"}
        
        # Update the budget
        budget_service = client.get_service("CampaignBudgetService")
        budget_operation = client.get_type("CampaignBudgetOperation")
        budget = budget_operation.update
        budget.resource_name = budget_service.campaign_budget_path(customer_id, budget_id)
        budget.amount_micros = budget_micros
        
        budget_operation.update_mask = client.get_type("FieldMask")
        budget_operation.update_mask.paths.append("amount_micros")
        
        budget_service.mutate_campaign_budgets(
            customer_id=customer_id, operations=[budget_operation]
        )
        
        return {
            "success": True,
            "campaign_id": campaign_id,
            "budget_micros": budget_micros,
            "budget_inr": budget_micros / 1000000
        }
        
    except GoogleAdsException as ex:
        return {"success": False, "error": str(ex)}

async def get_ad_groups_impl(customer_id: str, campaign_id: str) -> Dict[str, Any]:
    """Get ad groups in a campaign"""
    try:
        client = get_google_ads_client()
        ga_service = client.get_service("GoogleAdsService")
        
        query = f"""
            SELECT
                ad_group.id,
                ad_group.name,
                ad_group.status,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros
            FROM ad_group
            WHERE campaign.id = {campaign_id}
              AND segments.date DURING LAST_30_DAYS
        """
        
        response = ga_service.search(customer_id=customer_id, query=query)
        
        ad_groups = []
        for row in response:
            ad_groups.append({
                "id": row.ad_group.id,
                "name": row.ad_group.name,
                "status": row.ad_group.status.name,
                "impressions": row.metrics.impressions,
                "clicks": row.metrics.clicks,
                "cost_inr": row.metrics.cost_micros / 1000000
            })
        
        return {"success": True, "ad_groups": ad_groups, "count": len(ad_groups)}
        
    except GoogleAdsException as ex:
        return {"success": False, "error": str(ex)}

async def get_daily_report_impl(customer_id: str, days: int = 7) -> Dict[str, Any]:
    """Get daily performance breakdown"""
    try:
        client = get_google_ads_client()
        ga_service = client.get_service("GoogleAdsService")
        
        query = f"""
            SELECT
                segments.date,
                metrics.impressions,
                metrics.clicks,
                metrics.cost_micros,
                metrics.conversions
            FROM customer
            WHERE segments.date DURING LAST_{days}_DAYS
            ORDER BY segments.date DESC
        """
        
        response = ga_service.search(customer_id=customer_id, query=query)
        
        daily_data = []
        for row in response:
            daily_data.append({
                "date": row.segments.date,
                "impressions": row.metrics.impressions,
                "clicks": row.metrics.clicks,
                "cost_inr": row.metrics.cost_micros / 1000000,
                "conversions": row.metrics.conversions
            })
        
        return {"success": True, "daily_report": daily_data, "days": days}
        
    except GoogleAdsException as ex:
        return {"success": False, "error": str(ex)}

# Route tool calls to implementations
async def execute_tool(tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Execute a tool based on its name"""
    
    tool_map = {
        "get_campaigns": get_campaigns_impl,
        "get_campaign_insights": get_campaign_insights_impl,
        "search_campaign_by_name": search_campaign_by_name_impl,
        "get_account_insights": get_account_insights_impl,
        "pause_campaign": pause_campaign_impl,
        "resume_campaign": resume_campaign_impl,
        "update_campaign_budget": update_campaign_budget_impl,
        "get_ad_groups": get_ad_groups_impl,
        "get_daily_report": get_daily_report_impl
    }
    
    if tool_name in tool_map:
        return await tool_map[tool_name](**arguments)
    else:
        return {"error": f"Unknown tool: {tool_name}"}

# MCP SSE Endpoint
@app.post("/mcp")
async def mcp_endpoint(request: Request):
    """MCP Server-Sent Events endpoint"""
    
    async def event_generator():
        """Generate SSE events for MCP protocol"""
        body = await request.json()
        
        # Handle list tools request
        if body.get("method") == "tools/list":
            response = {
                "tools": TOOLS
            }
            yield f"data: {json.dumps(response)}\n\n"
        
        # Handle tool call request
        elif body.get("method") == "tools/call":
            tool_name = body.get("params", {}).get("name")
            arguments = body.get("params", {}).get("arguments", {})
            
            # Execute the tool
            result = await execute_tool(tool_name, arguments)
            
            response = {
                "content": [
                    {
                        "type": "text",
                        "text": json.dumps(result, indent=2)
                    }
                ]
            }
            yield f"data: {json.dumps(response)}\n\n"
        
        else:
            error_response = {"error": "Unknown method"}
            yield f"data: {json.dumps(error_response)}\n\n"
    
    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
        }
    )

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "ok",
        "service": "Google Ads MCP Server",
        "version": "1.0.0",
        "tools": len(TOOLS)
    }

@app.get("/health")
async def health():
    """Health check"""
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8080))
    uvicorn.run(app, host="0.0.0.0", port=port)
