"""Buggy solution for the sample task (intentionally wrong).

Task: return the largest number in a list of numbers.

Bug: the loop uses ``range(len(numbers) - 1)``, an off-by-one error, so
the last element is never checked. It fails whenever the maximum is
the last element of the list.
"""


def find_max(numbers):
    """Return the largest number in ``numbers`` (None for an empty list)."""
    if not numbers:
        return None
    largest = numbers[0]
    for i in range(len(numbers) - 1):  # BUG: skips the last element
        if numbers[i] > largest:
            largest = numbers[i]
    return largest
