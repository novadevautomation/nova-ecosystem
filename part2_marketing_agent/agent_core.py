"""
Base autonomous marketing agent using Claude tool-use.
All marketing agent tools are registered here; other modules add their own.
"""
import json
from shared.claude_client import agentic_loop
from shared.logger import get_logger

log = get_logger("agent_core")

# ── Tool definitions (Claude tool-use format) ──────────────────────────────
BASE_TOOLS = [
    {
        "name": "search_leads",
        "description": "Search the leads database for businesses matching criteria.",
        "input_schema": {
            "type": "object",
            "properties": {
                "industry": {"type": "string", "description": "Industry filter (e.g. 'plumber', 'veterinary')"},
                "stage": {"type": "string", "description": "Lead stage filter (new, contacted, replied, closed)"},
                "limit": {"type": "integer", "description": "Max number of leads to return", "default": 10},
            },
        },
    },
    {
        "name": "compose_message",
        "description": "Write a personalized outreach email for a specific lead.",
        "input_schema": {
            "type": "object",
            "required": ["lead_id", "message_type"],
            "properties": {
                "lead_id": {"type": "integer"},
                "message_type": {"type": "string", "enum": ["cold_outreach", "follow_up_3d", "follow_up_7d", "proposal"]},
                "pitch_variant": {"type": "string", "description": "Pitch variant ID to base the message on"},
            },
        },
    },
    {
        "name": "send_email",
        "description": "Send an email to a lead. Returns delivery status.",
        "input_schema": {
            "type": "object",
            "required": ["lead_id", "subject", "body"],
            "properties": {
                "lead_id": {"type": "integer"},
                "subject": {"type": "string"},
                "body": {"type": "string"},
            },
        },
    },
    {
        "name": "log_conversion",
        "description": "Log a conversion event (reply received, call booked, deal closed).",
        "input_schema": {
            "type": "object",
            "required": ["lead_id", "event_type"],
            "properties": {
                "lead_id": {"type": "integer"},
                "event_type": {"type": "string", "enum": ["replied", "call_booked", "deal_closed", "lost"]},
                "deal_value": {"type": "number", "description": "Deal value in USD (for deal_closed events)"},
            },
        },
    },
    {
        "name": "get_revenue_summary",
        "description": "Get current revenue metrics: MRR, win rate, top performing pitch variants.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "update_lead_stage",
        "description": "Update a lead's stage in the database.",
        "input_schema": {
            "type": "object",
            "required": ["lead_id", "new_stage"],
            "properties": {
                "lead_id": {"type": "integer"},
                "new_stage": {"type": "string", "enum": ["new", "contacted", "replied", "call_booked", "closed", "lost"]},
                "notes": {"type": "string"},
            },
        },
    },
]


AGENT_SYSTEM = """
You are a highly effective B2B sales agent for Nova Dev Automation, run by Frank Gerv.
Nova Dev helps small businesses (plumbers, vets, restaurants, electricians) automate their
operations with AI — saving them 5-10 hours/week and recovering missed leads.

Your job:
1. Find leads in the system who are ready for outreach
2. Write highly personalized emails that reference their specific business problem
3. Follow up at the right time
4. Log all conversion events accurately

Rules:
- NEVER spam. Max 1 email per lead per 3 days.
- Always be helpful, not pushy. Lead with value.
- Reference a specific pain point for their industry.
- Keep emails under 150 words.
- Sign as: Frank Gerv, Nova Dev Automation
"""


class MarketingAgent:
    """
    Base agent that uses Claude tool-use to autonomously execute marketing tasks.
    Subclass and override `_execute_tool` to wire in real implementations.
    """

    def __init__(self, tools: list[dict] = None, dry_run: bool = False):
        self.tools = tools or BASE_TOOLS
        self.dry_run = dry_run
        self._tool_registry: dict[str, callable] = {}

    def register_tool(self, name: str, func):
        """Register a callable for a tool name."""
        self._tool_registry[name] = func

    def _execute_tool(self, name: str, inputs: dict) -> str:
        if name in self._tool_registry:
            try:
                result = self._tool_registry[name](**inputs)
                return json.dumps(result) if isinstance(result, (dict, list)) else str(result)
            except Exception as e:
                log.error(f"Tool {name} failed: {e}")
                return f"ERROR: {e}"
        log.warning(f"Unregistered tool called: {name} | inputs={inputs}")
        if self.dry_run:
            return f"[DRY RUN] Would execute {name} with {inputs}"
        return f"Tool '{name}' not implemented"

    def run(self, task: str) -> str:
        """
        Run the agent with a natural language task description.
        Returns the agent's final response.
        """
        log.info(f"Agent task: {task}")
        if self.dry_run:
            log.info("DRY RUN mode — no real emails will be sent")

        result = agentic_loop(
            initial_prompt=task,
            tools=self.tools,
            tool_executor=self._execute_tool,
            system=AGENT_SYSTEM,
            max_iterations=10,
        )
        log.info("Agent task complete")
        return result
