"""Deterministic thermal erosion for 16-bit heightmap samples."""
import math

_N = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))

def thermal_erosion(samples, cell_size_cm, talus_deg, iterations, rate):
    if cell_size_cm <= 0 or not 5 <= talus_deg <= 80 or not 0 <= iterations <= 200 or not 0 <= rate <= .5:
        raise ValueError("invalid thermal erosion parameters")
    result = [list(row) for row in samples]
    threshold = math.tan(math.radians(talus_deg)) * cell_size_cm
    for _ in range(iterations):
        delta = [[0.0] * len(result[0]) for _ in result]
        for r in range(len(result)):
            for c in range(len(result[0])):
                lower = [(result[r][c] - result[r + dr][c + dc] - threshold, dr, dc)
                         for dr, dc in _N if 0 <= r + dr < len(result) and 0 <= c + dc < len(result[0])
                         and result[r][c] - result[r + dr][c + dc] > threshold]
                for excess, dr, dc in lower:
                    amount = min(result[r][c] - result[r + dr][c + dc] - threshold, excess) * rate / 2
                    delta[r][c] -= amount; delta[r + dr][c + dc] += amount
        result = [[max(0, min(65535, int(round(result[r][c] + delta[r][c])))) for c in range(len(result[0]))] for r in range(len(result))]
    return result
