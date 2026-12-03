"""Trivia questions for the end-of-round quiz, transcribed from
questions.md (that file is the human-editable source; this module is
what the game actually reads). Keyed by the exact Habitat.name strings
in habitats.py."""

import random
from dataclasses import dataclass


@dataclass(frozen=True)
class QuizQuestion:
    text: str
    options: tuple[str, ...]
    correct_index: int


QUESTIONS_BY_HABITAT: dict[str, tuple[QuizQuestion, ...]] = {
    "Patrick": (
        QuizQuestion(
            "Sea urchins helped grow the starfish population. How else could "
            "it increase the biodiversity of the ocean? It:",
            (
                "Keeps the tourists away with sharp objects",
                "Decreases the starfish population and creates unbalance in "
                "the food chain",
                "Decreases the kelp plot that predators use to hide and "
                "scope out their prey, providing the ability for fish and "
                "other small animals to flourish",
                "Adds more colors for the fish to see",
            ),
            correct_index=2,
        ),
    ),
    "SpongeBob": (
        QuizQuestion(
            "Why was the coral important for the sea sponges' environment?",
            (
                "The coral provides a space for predators to live in. This "
                "led to an increased predator population, and an "
                "imbalanced habitat.",
                "The coral provided a space for many types of creatures to "
                "live and increased the biodiversity of the ocean. This led "
                "to a more balanced and healthier ecosystem.",
                "The coral acted as a source of food for the ocean "
                "creatures. This led to all the animals growing in "
                "population and all the coral being eaten.",
                "The coral gives SpongeBob a place to party and have "
                "friends over.",
            ),
            correct_index=1,
        ),
    ),
    "Mr. Krabs": (
        QuizQuestion(
            "What does Mr. Krabs like to eat?",
            ("Fish", "Kelp", "Rocks", "Jellyfish"),
            correct_index=0,
        ),
        QuizQuestion(
            "Why does Mr. Krabs like clams?",
            (
                "Crabs eat clams for food",
                "Clams eat crabs",
                "Clams only eat fish",
                "Clams stay far away from crabs",
            ),
            correct_index=0,
        ),
        QuizQuestion(
            "Why does Mr. Krabs like mud?",
            (
                "Mud is a comfy place for crabs to rest",
                "Mud is full of bugs to eat",
                "Mud is somewhere crabs avoid",
                "Mud helps crabs make money",
            ),
            correct_index=0,
        ),
        QuizQuestion(
            "Why does Mr. Krabs like fish?",
            (
                "Crabs eat fish",
                "Fish help keep the water clean for crabs",
                "Fish eat crabs",
                "Crabs can live just fine without fish",
            ),
            correct_index=0,
        ),
    ),
    "Squidward": (
        QuizQuestion(
            "Adding coral to an octopus environment gives it places to hide "
            "and blend into; how does that help increase biodiversity in "
            "the ocean?",
            (
                "It will decrease biodiversity because coral will take up "
                "too much space for anything else to survive",
                "Octopi will go extinct because they'll stay hidden and get "
                "no sunlight",
                "The octopi population will rise again, evening out its "
                "prey population and providing for its predators",
                "It makes for a good party trick",
            ),
            correct_index=2,
        ),
    ),
    "Sandy": (
        QuizQuestion(
            "Why does planting acorns help Sandy's home?",
            ("Acorns help trees grow", "Acorns are fun to throw around", "Acorns are good to use as a pillow"),
            correct_index=0,
        ),
        QuizQuestion(
            "What does the sun help Sandy with?",
            ("Trees need the sun to grow", "The sun is nice to look at", "Sandy likes to tan"),
            correct_index=0,
        ),
        QuizQuestion(
            "Why does Sandy have trees in her habitat?",
            (
                "They add color and make her happy",
                "They provide oxygen and soak up carbon dioxide",
                "They tell her what season it is when the leaves change colors",
            ),
            correct_index=1,
        ),
    ),
}


def random_question(habitat_name: str) -> QuizQuestion:
    return random.choice(QUESTIONS_BY_HABITAT[habitat_name])
