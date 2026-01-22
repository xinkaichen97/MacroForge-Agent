"""Main entry point for the MacroForge Agent system."""

import asyncio
import os

from google.genai import types

from .orchestrator import (
    create_runner,
    create_runner_with_plugins,
    run_session,
    APP_NAME,
    USER_ID,
)


def setup_api_key():
    """Set up the Google API key from environment or Kaggle secrets."""
    if os.environ.get("GOOGLE_API_KEY"):
        print("✓ Using GOOGLE_API_KEY from environment")
        return True

    try:
        from kaggle_secrets import UserSecretsClient
        api_key = UserSecretsClient().get_secret("GOOGLE_API_KEY")
        os.environ["GOOGLE_API_KEY"] = api_key
        print("✓ Gemini API key setup complete from Kaggle secrets")
        return True
    except Exception as e:
        print(
            f"🔑 Authentication Error: Please set GOOGLE_API_KEY environment variable "
            f"or add it to Kaggle secrets. Details: {e}"
        )
        return False


async def run_demo():
    """Run demonstration scenarios."""
    runner = create_runner()

    print("\n" + "=" * 70)
    print("Scenario 1: Create a recipe with macro goals")
    print("=" * 70)
    question = "Create a 500 calorie breakfast with 30g protein."
    await runner.run_debug(question)

    print("\n" + "=" * 70)
    print("Scenario 2: Calculate macros")
    print("=" * 70)
    question = """I have this recipe:
- 150g chicken breast
- 200g sweet potato
- 50g spinach
Calculate the macros"""
    await runner.run_debug(question)

    print("\n" + "=" * 70)
    print("Scenario 3: Create shopping list")
    print("=" * 70)
    question = "Create a shopping list for: Grilled chicken with rice and broccoli (3 servings)"
    await runner.run_debug(question)

    print("\n" + "=" * 70)
    print("Scenario 4: Substitution")
    print("=" * 70)
    question = """Substitute chicken with beef in this recipe for similar protein content
- 150g chicken thigh
- 200g white rice
- 50g broccoli"""
    await runner.run_debug(question)


async def run_demo_with_plugins():
    """Run demo with plugins to track invocations."""
    runner = create_runner_with_plugins()

    print("\n" + "=" * 70)
    print("Demo with Plugins: Track agent and tool invocations")
    print("=" * 70)
    question = "Create a 500 calorie breakfast with 30g protein."
    await runner.run_debug(question)


async def run_interactive():
    """Run interactive chat session."""
    runner = create_runner()

    print("\n🏋️  Recipe Adaptation Engine - Interactive Mode")
    print("Type 'quit', 'exit', or 'q' to stop\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n\nGoodbye! 💪\n")
            break

        if user_input.lower() in ['quit', 'exit', 'q']:
            print("\nGoodbye! 💪\n")
            break

        if not user_input:
            continue

        print(f"\n{'=' * 70}")
        await run_session(runner, user_input, "interactive-session")
        print(f"{'=' * 70}\n")


async def run_memory_test():
    """Test shared memory across sessions."""
    runner = create_runner()

    print("\n" + "=" * 70)
    print("Memory Test: Verify shared memory works")
    print("=" * 70)

    await run_session(runner, "My favorite protein is chicken", "test-session-1")
    await run_session(runner, "What's my favorite protein?", "test-session-2")


def main():
    """Main entry point."""
    if not setup_api_key():
        return

    print("\n🏋️  MacroForge Agent: Recipe Adaptation Engine")
    print("=" * 50)
    print("\nAvailable commands:")
    print("  1. Run demo scenarios")
    print("  2. Run demo with plugins")
    print("  3. Run memory test")
    print("  4. Interactive mode")
    print("  q. Quit")

    while True:
        try:
            choice = input("\nSelect option (1-4, q): ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print("\n\nGoodbye!\n")
            break

        if choice == 'q':
            print("\nGoodbye!\n")
            break
        elif choice == '1':
            asyncio.run(run_demo())
        elif choice == '2':
            asyncio.run(run_demo_with_plugins())
        elif choice == '3':
            asyncio.run(run_memory_test())
        elif choice == '4':
            asyncio.run(run_interactive())
        else:
            print("Invalid option. Please select 1-4 or q.")


if __name__ == "__main__":
    main()
