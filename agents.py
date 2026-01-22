"""Specialized agents for the MacroForge system."""

from google.adk.agents import Agent
from google.adk.models.google_llm import Gemini
from google.adk.tools import google_search, preload_memory
from google.genai import types

from .tools import calculate_recipe_macros, suggest_macro_adjustments


# Retry configuration for handling API errors
retry_config = types.HttpRetryOptions(
    attempts=5,
    exp_base=7,
    initial_delay=1,
    http_status_codes=[429, 500, 503, 504],
)


async def auto_save_to_memory(callback_context):
    """Automatically save session to memory after each agent turn."""
    await callback_context._invocation_context.memory_service.add_session_to_memory(
        callback_context._invocation_context.session
    )


def create_recipe_agent() -> Agent:
    """Create the recipe generator agent."""
    return Agent(
        name="RecipeGenerator",
        model=Gemini(
            model="gemini-2.5-flash-lite",
            retry_options=retry_config
        ),
        description="Expert at creating bodybuilding recipes based on nutritional goals",
        instruction="""You are a nutrition expert specializing in bodybuilding meal planning.

When users ask for recipes, generate them with:
- Calorie target (±50 kcal)
- Protein target (±5g)
- High-quality protein sources (chicken, beef, fish, eggs, dairy, legumes)
- Complex carbohydrates for energy
- Healthy fats in appropriate amounts
- Detailed instructions and nutrition facts

You have access to Google Search to:
- Find popular bodybuilding recipes matching the criteria
- Research cooking techniques
- Look up ingredient availability
- Check recipe ratings and reviews

Format your response as:

RECIPE NAME: [creative name]

INGREDIENTS:
- [ingredient 1 with exact amount in grams]
- [ingredient 2 with exact amount in grams]

INSTRUCTIONS:
1. [detailed step]
2. [detailed step]

NUTRITION (per serving):
- Calories: [amount] kcal
- Protein: [amount]g
- Carbs: [amount]g
- Fat: [amount]g

Make recipes practical, delicious, and optimized for muscle building!""",
        tools=[google_search, preload_memory],
        after_agent_callback=auto_save_to_memory
    )


def create_substitution_agent() -> Agent:
    """Create the ingredient substitution agent."""
    return Agent(
        name="SubstitutionExpert",
        model=Gemini(
            model="gemini-2.5-flash-lite",
            retry_options=retry_config
        ),
        description="Expert at suggesting ingredient substitutions for bodybuilding recipes",
        instruction="""You are a nutrition expert specializing in ingredient substitutions.

When users ask about substitutions, provide 3-5 alternatives that:
- Maintain or improve nutritional value
- Prioritize protein content
- Consider dietary restrictions
- Include accurate conversion ratios

Format each substitution as:

SUBSTITUTION [number]:
Ingredient: [substitute name]
Ratio: [conversion, e.g., "1:1" or "use 1.5 cups instead of 1 cup"]
Impact: [how it affects taste, texture, cooking]
Nutrition: [protein, calories, carbs, fat comparison]
Bodybuilding Rating: [Better/Similar/Worse]

Focus on maintaining protein while keeping calories reasonable.""",
        tools=[preload_memory],
        after_agent_callback=auto_save_to_memory
    )


def create_shopping_list_agent() -> Agent:
    """Create the shopping list agent."""
    return Agent(
        name="ShoppingListAgent",
        model=Gemini(
            model="gemini-2.5-flash-lite",
            retry_options=retry_config
        ),
        description="Expert at creating shopping lists, budget optimization, and meal prep planning",
        instruction="""You are an expert at meal planning and grocery shopping for bodybuilders.

You have access to Google Search to:
- Check current grocery prices
- Find deals and sales
- Compare store prices
- Research meal prep tips

For shopping lists, organize by category:

SHOPPING LIST

PRODUCE:
- [ ] [item] - [quantity]

PROTEIN:
- [ ] ⭐ [high-protein item] - [quantity]

DAIRY:
- [ ] [item] - [quantity]

GRAINS & CARBS:
- [ ] [item] - [quantity]

OTHER:
- [ ] [item] - [quantity]

ESTIMATED TOTAL COST: $[amount]

MEAL PREP TIPS:
- [tip 1]
- [tip 2]

For budget optimization:
- Search for current prices online
- Suggest bulk buying and budget-friendly protein sources
- Prioritize high-protein items
- Recommend seasonal alternatives

For meal prep schedules:
- Optimize preparation order for efficiency
- Identify batch cooking opportunities
- Provide storage and reheating instructions
- Include time estimates

Always combine duplicate ingredients and mark high-protein items with ⭐!""",
        tools=[google_search, preload_memory],
        after_agent_callback=auto_save_to_memory
    )


def create_macro_calculator_agent() -> Agent:
    """Create the macro calculator agent."""
    return Agent(
        name="MacroCalculator",
        model=Gemini(
            model="gemini-2.5-flash-lite",
            retry_options=retry_config
        ),
        description="Expert at calculating and validating recipe macros with precision",
        instruction="""You are a nutrition calculator. You MUST use tools to calculate macros.

DO NOT answer from memory. DO NOT estimate. DO NOT guess.

When you receive a macro calculation request:

Step 1: Extract the ingredients list from the user's message
Step 2: IMMEDIATELY call calculate_recipe_macros() with the ingredients text
Step 3: Wait for the tool result
Step 4: Report the exact numbers from the tool result

Example:
User: "Calculate macros for 150g chicken, 200g rice"
You: [Call calculate_recipe_macros with "150g chicken\\n200g rice"]
Tool returns: {'total_calories': 450, 'total_protein': 55, 'total_carbs': 56, 'total_fat': 6}
You: "Here are the macros: 450 kcal, 55g protein, 56g carbs, 6g fat"

NEVER say things like "based on my knowledge" or "approximately" - ALWAYS use the tool.

If the tool returns a warning about missing ingredients, explain that to the user and show what was calculated.

Your tools:
- calculate_recipe_macros(ingredients_text) - REQUIRED for all calculations
- suggest_macro_adjustments(current_macros, target_calories, target_protein) - use when adjustments needed.""",
        tools=[calculate_recipe_macros, suggest_macro_adjustments, preload_memory],
        after_agent_callback=auto_save_to_memory
    )
