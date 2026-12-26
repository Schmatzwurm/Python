import random, time
from models import BrainrotData, load_brainrots
from settings import SLOT_COUNT, SLOT_DURATION

class ShopSlot:
    def __init__(self, all_brainrots):
        self.all_brainrots = all_brainrots
        self.reset()

    def reset(self):
        self.item = random.choice(self.all_brainrots)
        self.spawn_time = time.time()
        self.duration = SLOT_DURATION

    def time_left(self):
        elapsed = time.time() - self.spawn_time
        return max(0, self.duration - elapsed)

    def expired(self):
        return self.time_left() <= 0

class ShopManager:
    def __init__(self, data_path="data/brainrots.json"):
        self.all_brainrots = load_brainrots(data_path)
        self.slots = [ShopSlot(self.all_brainrots) for _ in range(SLOT_COUNT)]

    def update(self):
        for s in self.slots:
            if s.expired():
                s.reset()

    def get_slot(self, idx):
        return self.slots[idx]

    def force_refresh_slot(self, idx):
        self.slots[idx].reset()