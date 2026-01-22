"""Custom tools for macro calculation and adjustment suggestions."""

import re
from .nutrition_db import NUTRITION_DB


def calculate_recipe_macros(ingredients_text: str) -> dict:
    """
    Calculate total macros for a recipe based on ingredients.

    Args:
        ingredients_text: Recipe ingredients as text (e.g., "200g chicken breast, 150g rice")

    Returns:
        Dictionary with total calories, protein, carbs, fat
    """
    total_calories = 0
    total_protein = 0
    total_carbs = 0
    total_fat = 0

    parsed_ingredients = []
    missing_ingredients = []

    # Parse ingredients (simple regex for demo)
    lines = ingredients_text.lower().split('\n')
    for line in lines:
        if not line.strip():
            continue

        # Match patterns like "200g chicken" or "1 cup rice"
        match = re.search(
            r'(\d+\.?\d*)\s*(g|grams?|oz|ounces?|cup|cups?|tbsp?|tablespoons?|tsp|teaspoons?)\s*(.+)',
            line
        )
        if match:
            amount = float(match.group(1))
            unit = match.group(2)
            ingredient = match.group(3).strip(' -,.!?()[]')

            # Convert to grams
            if 'cup' in unit:
                amount = amount * 200  # rough conversion
            elif 'oz' in unit or 'ounce' in unit:
                amount = amount * 28.35
            elif 'tbsp' in unit or 'tablespoon' in unit:
                amount = amount * 15
            elif 'tsp' in unit or 'teaspoon' in unit:
                amount = amount * 5

            # Find matching ingredient in database
            found = False
            for db_ingredient, nutrition in NUTRITION_DB.items():
                if db_ingredient in ingredient or ingredient in db_ingredient:
                    # Scale nutrition to actual amount (DB is per 100g)
                    factor = amount / 100
                    calories = nutrition['calories'] * factor
                    protein = nutrition['protein'] * factor
                    carbs = nutrition['carbs'] * factor
                    fat = nutrition['fat'] * factor

                    total_calories += calories
                    total_protein += protein
                    total_carbs += carbs
                    total_fat += fat

                    parsed_ingredients.append({
                        'ingredient': db_ingredient,
                        'amount_g': round(amount, 1),
                        'calories': round(calories, 1),
                        'protein': round(protein, 1),
                        'carbs': round(carbs, 1),
                        'fat': round(fat, 1)
                    })
                    found = True
                    break

            if not found:
                missing_ingredients.append(f"{amount}g {ingredient}")

    result = {
        'total_calories': round(total_calories, 1),
        'total_protein': round(total_protein, 1),
        'total_carbs': round(total_carbs, 1),
        'total_fat': round(total_fat, 1),
        'ingredients': parsed_ingredients,
        'summary': (
            f"Total: {round(total_calories)} kcal | "
            f"{round(total_protein)}g protein | "
            f"{round(total_carbs)}g carbs | "
            f"{round(total_fat)}g fat"
        )
    }

    if missing_ingredients:
        result['warning'] = (
            f"Could not find in database: {', '.join(missing_ingredients)}. "
            "Calculations may be incomplete."
        )
        result['note'] = (
            "The recipe generator's nutrition estimates are more comprehensive "
            "than the macro calculator's database."
        )

    return result


def suggest_macro_adjustments(
    current_macros: dict,
    target_calories: int,
    target_protein: int
) -> dict:
    """
    Suggest ingredient adjustments to hit macro targets.

    Args:
        current_macros: Current macro totals
        target_calories: Target calories
        target_protein: Target protein in grams

    Returns:
        Suggestions for adjustments
    """
    cal_diff = target_calories - current_macros['total_calories']
    protein_diff = target_protein - current_macros['total_protein']

    suggestions = []

    # Protein too low
    if protein_diff > 5:
        # Calculate amount of chicken breast needed (31g protein per 100g)
        chicken_needed = (protein_diff / 31) * 100
        # Calculate whey protein needed (80g protein per 100g)
        whey_needed = (protein_diff / 80) * 100
        suggestions.append(
            f"Add {round(chicken_needed)}g chicken breast or {round(whey_needed)}g "
            f"whey protein to increase protein by {round(protein_diff)}g"
        )

    # Protein too high
    elif protein_diff < -5:
        suggestions.append(
            f"Reduce protein source by approximately {round(abs(protein_diff) * 3.5)}g "
            f"to lower protein by {round(abs(protein_diff))}g"
        )

    # Calories too low
    if cal_diff > 50:
        if protein_diff > 0:
            # Need both calories and protein - suggest lean protein
            chicken_for_cals = cal_diff / 1.65
            suggestions.append(
                f"Add {round(chicken_for_cals)}g chicken breast to add "
                f"{round(cal_diff)} kcal and boost protein"
            )
        else:
            # Just need calories - suggest carbs
            rice_needed = cal_diff / 1.3  # 130 cal per 100g rice
            suggestions.append(
                f"Add {round(rice_needed)}g rice or {round(cal_diff / 3.89)}g oats "
                f"to add {round(cal_diff)} kcal"
            )

    # Calories too high
    elif cal_diff < -50:
        reduction_pct = (abs(cal_diff) / current_macros['total_calories']) * 100
        suggestions.append(
            f"Reduce all portions by approximately {round(reduction_pct)}% "
            f"to lower calories by {round(abs(cal_diff))} kcal"
        )

    if not suggestions:
        suggestions.append("Macros are within acceptable range!")

    return {
        'calorie_difference': round(cal_diff, 1),
        'protein_difference': round(protein_diff, 1),
        'suggestions': suggestions,
        'percentage_off': {
            'calories': round((cal_diff / target_calories) * 100, 1) if target_calories > 0 else 0,
            'protein': round((protein_diff / target_protein) * 100, 1) if target_protein > 0 else 0
        }
    }
