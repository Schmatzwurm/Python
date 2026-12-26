import time
from inventory import Inventory
from shop import ShopManager
from settings import START_EQUIP_SLOTS, REBIRTH_COST

class GameManager:
    def __init__(self):
        self.money = 0
        self.rebirths = 0
        self.rebirth_points = 0
        self.income_multiplier = 1.0
        self.spawn_speed_bonus = 0
        self.inventory = Inventory()
        self.shop = ShopManager()
        self.last_income_tick = time.time()

    def buy_from_slot(self, slot_index):
        slot = self.shop.get_slot(slot_index)
        price = slot.item.base_price
        if self.money < price: 
            return False, "Not enough money"
        self.money -= price
        owned = self.inventory.add(slot.item)
        # auto-equip if free slots
        if len(self.inventory.equipped) < self.equip_slots():
            self.inventory.equip(owned, self.equip_slots())
        slot.reset()
        return True, owned

    def equip_owned(self, owned):
        return self.inventory.equip(owned, self.equip_slots())

    def equip_slots(self):
        # base slots = START_EQUIP_SLOTS + rebirths
        return START_EQUIP_SLOTS + self.rebirths

    def passive_income_tick(self):
        now = time.time()
        if now - self.last_income_tick >= 1.0:
            total = 0
            for ob in self.inventory.equipped:
                total += ob.data.value
            total = int(total * self.income_multiplier)
            self.money += total
            self.last_income_tick = now

    def do_rebirth(self):
        cost = REBIRTH_COST + (self.rebirths * 200)  # scale cost
        if self.money < cost:
            return False
        self.money = 0
        self.inventory.clear()
        self.rebirths += 1
        self.rebirth_points += 1
        self.income_multiplier += 0.05
        return True