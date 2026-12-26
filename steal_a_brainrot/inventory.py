from models import OwnedBrainrot

class Inventory:
    def __init__(self):
        self.owned = []   # list of OwnedBrainrot
        self.equipped = []  # references to OwnedBrainrot

    def add(self, bdata):
        ob = OwnedBrainrot(bdata)
        self.owned.append(ob)
        return ob

    def equip(self, owned: OwnedBrainrot, slots_available: int):
        if owned in self.equipped: return False
        if len(self.equipped) >= slots_available: return False
        self.equipped.append(owned)
        return True

    def clear(self):
        self.owned.clear()
        self.equipped.clear()