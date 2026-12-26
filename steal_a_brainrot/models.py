import json, random
from dataclasses import dataclass

@dataclass
class BrainrotData:
    id: str
    name: str
    rarity: str
    value: int
    base_price: int
    color: tuple

def load_brainrots(path="data/brainrots.json"):
    with open(path, "r", encoding="utf-8") as f:
        arr = json.load(f)
    return [BrainrotData(**{
        "id": a["id"],
        "name": a["name"],
        "rarity": a["rarity"],
        "value": int(a["value"]),
        "base_price": int(a["base_price"]),
        "color": tuple(a["color"])
    }) for a in arr]

class OwnedBrainrot:
    def __init__(self, data: BrainrotData):
        self.data = data
        self.acquired_at = None
        self.traits = []  # optional
    def display_name(self):
        return self.data.name
