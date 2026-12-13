"""Pre-registered pure policies; neither future fills nor broker clients are inputs."""
from .market import valid_quote


def endpoint(path):
    if path is None:
        return None
    return (path[-1] > path[0]) - (path[-1] < path[0])


def residence(path, count):
    direction = endpoint(path)
    if not direction:
        return direction
    return direction if sum(direction * (price - path[0]) > 0 for price in path[1:]) >= count else 0


def triangle(quotes, decision_ms, buffer_bp):
    if len(quotes) != 3 or not all(map(valid_quote, quotes)):
        return None
    stamps = [q[0] for q in quotes]
    if not decision_ms - 5000 <= min(stamps) <= max(stamps) < decision_ms or max(stamps) - min(stamps) > 3000:
        return None
    direct, eurjpy, usdjpy = quotes
    hurdle = 1 + buffer_bp / 10000
    if eurjpy[1] / usdjpy[2] > direct[2] * hurdle:
        return 1
    if direct[1] > eurjpy[2] / usdjpy[1] * hurdle:
        return -1
    return 0
