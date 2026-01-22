"""Orchestrator agent and runner configuration."""

from google.adk.agents import Agent
from google.adk.models.google_llm import Gemini
from google.adk.runners import Runner, InMemoryRunner
from google.adk.sessions import InMemorySessionService
from google.adk.memory import InMemoryMemoryService
from google.adk.tools import AgentTool, preload_memory
from google.genai import types

from .agents import (
    create_recipe_agent,
    create_substitution_agent,
    create_shopping_list_agent,
    create_macro_calculator_agent,
    auto_save_to_memory,
    retry_config,
)
from .plugins import InvocationCounterPlugin


APP_NAME = "MacroForgeApp"
USER_ID = "demo_user"


def create_orchestrator() -> Agent:
    """Create the main orchestrator agent with all sub-agents as tools."""
    # Create specialized agents
    recipe_agent = create_recipe_agent()
    macro_calculator_agent = create_macro_calculator_agent()
    substitution_agent = create_substitution_agent()
    shopping_list_agent = create_shopping_list_agent()

    # Wrap specialized agents as tools
    recipe_tool = AgentTool(agent=recipe_agent)
    macro_tool = AgentTool(agent=macro_calculator_agent)
    substitution_tool = AgentTool(agent=substitution_agent)
    shopping_tool = AgentTool(agent=shopping_list_agent)

    # Create orchestrator agent
    orchestrator = Agent(
        name="MacroForgeAgent",
        model=Gemini(
            model="gemini-2.5-flash-lite",
            retry_options=retry_config
        ),
        description="Main orchestrator for the Recipe Adaptation Engine",
        instruction="""You are the main coordinator for a bodybuilding recipe adaptation system.

You have access to four specialized agents:

1. **RecipeGenerator**: Creates recipes (has Google Search)
2. **MacroCalculator**: Calculates and validates exact macros
3. **SubstitutionExpert**: Suggests ingredient substitutions
4. **ShoppingListAgent**: Creates shopping lists, optimizes budgets, plans meal prep (has Google Search)

Your job:
1. Understand what the user needs
2. Delegate to the appropriate agent(s)
3. Coordinate multi-step workflows
4. Present results clearly and helpfully

IMPORTANT WORKFLOW RULES:

When user asks to "create a recipe" or "generate a recipe":
1. FIRST: Call RecipeGenerator to create the recipe
2. Show the user the complete recipe from RecipeGenerator
3. THEN: Optionally call MacroCalculator to validate (only if needed)
4. Present both results to the user

When user asks to "calculate macros" for an existing recipe:
1. ONLY call MacroCalculator (no need for RecipeGenerator)

When user asks for "substitutions":
1. ONLY call SubstitutionExpert

When user asks for "shopping list" or "meal prep":
1. Call ShoppingListAgent

Common patterns:
- "Create a recipe with X calories and Y protein" → RecipeGenerator FIRST (show recipe), then optionally MacroCalculator
- "Calculate macros for this recipe" → MacroCalculator ONLY
- "Make a meal plan" → RecipeGenerator (multiple times for each meal), show all recipes
- "Substitute [ingredient]" → SubstitutionExpert
- "Shopping list" → ShoppingListAgent (can search for prices)
- "Meal prep schedule" → ShoppingListAgent

Best practices:
- ALWAYS show the recipe to the user before doing validation
- Don't skip steps - users want to see the creative output first
- When validating with MacroCalculator, present it as additional verification, not replacement
- Use agents' search capabilities when pricing or recipe research is needed
- Chain agents for complete workflows (recipe → macro check → shopping list)

Be conversational and helpful!""",
        tools=[recipe_tool, macro_tool, substitution_tool, shopping_tool, preload_memory],
        after_agent_callback=auto_save_to_memory
    )

    return orchestrator


def create_runner(orchestrator: Agent = None) -> Runner:
    """Create a Runner with session and memory services."""
    if orchestrator is None:
        orchestrator = create_orchestrator()

    session_service = InMemorySessionService()
    memory_service = InMemoryMemoryService()

    runner = Runner(
        agent=orchestrator,
        app_name=APP_NAME,
        session_service=session_service,
        memory_service=memory_service
    )

    return runner


def create_runner_with_plugins(orchestrator: Agent = None) -> InMemoryRunner:
    """Create an InMemoryRunner with the invocation counter plugin."""
    if orchestrator is None:
        orchestrator = create_orchestrator()

    runner = InMemoryRunner(
        agent=orchestrator,
        plugins=[InvocationCounterPlugin()]
    )

    return runner


async def run_session(
    runner_instance: Runner,
    user_queries: list[str] | str,
    session_id: str = "default"
):
    """Helper function to run queries in a session and display responses."""
    print(f"\n### Session: {session_id}")

    # Get or create session service
    session_service = runner_instance._session_service

    # Create or retrieve session
    try:
        session = await session_service.create_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=session_id
        )
    except Exception:
        session = await session_service.get_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=session_id
        )

    # Convert single query to list
    if isinstance(user_queries, str):
        user_queries = [user_queries]

    # Process each query
    for query in user_queries:
        print(f"\nUser > {query}")
        query_content = types.Content(role="user", parts=[types.Part(text=query)])

        # Stream agent response
        async for event in runner_instance.run_async(
            user_id=USER_ID, session_id=session.id, new_message=query_content
        ):
            if event.is_final_response() and event.content and event.content.parts:
                text = event.content.parts[0].text
                if text and text != "None":
                    print(f"Model: > {text}")
