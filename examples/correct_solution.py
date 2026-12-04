"""Correct solution for the sample task.

Task: return the largest number in a list of numbers.
"""


def find_max(numbers):
    """Return the largest number in ``numbers`` (None for an empty list)."""
    if not numbers:
        return None
    largest = numbers[0]
    for n in numbers[1:]:
        if n > largest:
            largest = n
    return largest
