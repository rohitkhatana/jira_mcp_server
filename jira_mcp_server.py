#!/usr/bin/env python3
import os
import asyncio
from mcp.server import Server, NotificationOptions
from mcp.server.models import InitializationOptions
import mcp.server.stdio
import mcp.types as types
from jira import JIRA

# Initialize Jira client
jira_url = os.getenv('JIRA_URL')
jira_email = os.getenv('JIRA_EMAIL')
jira_token = os.getenv('JIRA_API_TOKEN')

# Only initialize JIRA client if credentials are provided
jira = None
if jira_url and jira_email and jira_token:
    jira = JIRA(
        server=jira_url,
        basic_auth=(jira_email, jira_token)
    )

server = Server("jira-server")

@server.list_tools()
async def handle_list_tools() -> list[types.Tool]:
    return [
        types.Tool(
            name="search_issues",
            description="Search Jira issues",
            inputSchema={
                "type": "object",
                "properties": {
                    "jql": {"type": "string", "description": "JQL query string"}
                },
                "required": ["jql"]
            }
        ),
        types.Tool(
            name="create_issue",
            description="Create a new Jira issue",
            inputSchema={
                "type": "object",
                "properties": {
                    "project": {"type": "string"},
                    "summary": {"type": "string"},
                    "description": {"type": "string"},
                    "issuetype": {"type": "string"}
                },
                "required": ["project", "summary", "issuetype"]
            }
        )
    ]

@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[types.TextContent]:
    if not jira:
        return [types.TextContent(
            type="text", 
            text="Error: Jira credentials not configured. Please set JIRA_URL, JIRA_EMAIL, and JIRA_API_TOKEN environment variables."
        )]
    
    try:
        if name == "search_issues":
            issues = jira.search_issues(arguments["jql"], maxResults=10)
            results = [f"{issue.key}: {issue.fields.summary}" for issue in issues]
            return [types.TextContent(type="text", text="\n".join(results) if results else "No issues found")]
        
        elif name == "create_issue":
            issue = jira.create_issue(
                project=arguments["project"],
                summary=arguments["summary"],
                description=arguments.get("description", ""),
                issuetype={'name': arguments["issuetype"]}
            )
            return [types.TextContent(type="text", text=f"Created issue: {issue.key}")]
        
        return [types.TextContent(type="text", text="Unknown tool")]
    
    except Exception as e:
        return [types.TextContent(type="text", text=f"Error: {str(e)}")]

async def main():
    async with mcp.server.stdio.stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="jira-mcp",
                server_version="0.1.0",
                capabilities=server.get_capabilities(
                    notification_options=NotificationOptions(),
                    experimental_capabilities={}
                )
            )
        )

if __name__ == "__main__":
    asyncio.run(main())