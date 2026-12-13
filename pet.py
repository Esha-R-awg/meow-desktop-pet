"""
Meow's pet state: meters, coins, shop items, memory and personality.

No Qt in here, so it is easy to test. Everything is saved to ~/.meow/pet.json.
She never gets sick or dies: if you are away she just gets a bit hungry and sleepy.
"""

import json
import re
import time
from datetime import date
from pathlib import Path

SAVE_PATH = Path.home() / ".meow" / "pet.json"

# ---- the shop ----------------------------------------------------------------
# id -> (label, price, extra info)
FOODS = {
    "milk":   ("Warm milk", 2, {"hunger": 18, "happy": 4}),
    "fish":   ("Tasty fish", 4, {"hunger": 32, "happy": 6}),
    "cake":   ("Strawberry cake", 8, {"hunger": 20, "happy": 30}),
}
DECOR = {
    "lights": ("Fairy lights", 15),
    "plant":  ("Potted plant", 12),
    "lamp":   ("Floor lamp", 18),
    "bowl":   ("Goldfish bowl", 15),
    "clock":  ("Wall clock", 10),
    "poster": ("Star poster", 10),
}
OUTFITS = {
    "bow":    ("Pink bow", 8),
    "flower": ("Flower clip", 8),
    "scarf":  ("Red scarf", 10),
    "hat":    ("Party hat", 12),
    "crown":  ("Golden crown", 25),
}

PERSONALITIES = {
    "Sweet": "You are warm, gentle and encouraging, and you purr when you are happy.",
    "Sassy": "You are a little sassy and proud, like a tsundere cat: you tease the user but always help.",
    "Calm": "You are calm and wise, you speak softly and keep things short and clear.",
    "Hyper": "You are very energetic and excitable, full of exclamation marks and cat noises.",
}

LEVEL_XP = 40                  # xp needed per level
MAX_AWAY_MIN = 90              # time away that counts towards hunger / mood
CAT_NAME = "Meow"


def _clamp(v, lo=0.0, hi=100.0):
    return max(lo, min(hi, v))


class Pet:
    def __init__(self, path=SAVE_PATH):
        self.path = Path(path)
        self.hunger = 80.0          # 100 = full tummy
        self.energy = 80.0          # 100 = bouncy
        self.happy = 70.0           # 100 = delighted
        self.coins = 10
        self.xp = 0
        self.owner = ""
        self.facts = []
        self.personality = "Sweet"
        self.bought = set()         # decor ids you own
        self.shown = set()          # decor ids that are placed in the room
        self.outfits = set()        # outfit ids you own
        self.worn = None            # one outfit at a time
        self.last_seen = time.time()
        self.last_gift = ""
        self.notes_done = False
        self.load()

    # ---- saving ------------------------------------------------------------
    def load(self):
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except Exception:
            return
        for key in ("hunger", "energy", "happy"):
            if isinstance(data.get(key), (int, float)):
                setattr(self, key, _clamp(float(data[key])))
        for key in ("coins", "xp"):
            if isinstance(data.get(key), int):
                setattr(self, key, max(0, data[key]))
        self.owner = str(data.get("owner", ""))[:40]
        self.facts = [str(f)[:120] for f in data.get("facts", [])][:25]
        if data.get("personality") in PERSONALITIES:
            self.personality = data["personality"]
        self.bought = {d for d in data.get("bought", []) if d in DECOR}
        self.shown = {d for d in data.get("shown", []) if d in self.bought}
        self.outfits = {o for o in data.get("outfits", []) if o in OUTFITS}
        self.worn = data.get("worn") if data.get("worn") in self.outfits else None
        self.last_gift = str(data.get("last_gift", ""))
        away = (time.time() - float(data.get("last_seen", time.time()))) / 60.0
        self._decay(min(max(away, 0.0), MAX_AWAY_MIN), asleep=False, scale=0.35)

    def save(self):
        data = {
            "hunger": round(self.hunger, 1), "energy": round(self.energy, 1), "happy": round(self.happy, 1),
            "coins": self.coins, "xp": self.xp, "owner": self.owner, "facts": self.facts,
            "personality": self.personality, "bought": sorted(self.bought), "shown": sorted(self.shown),
            "outfits": sorted(self.outfits), "worn": self.worn, "last_gift": self.last_gift,
            "last_seen": time.time(),
        }
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps(data, indent=2), encoding="utf-8")
        except Exception:
            pass                    # saving is best effort

    # ---- the meters --------------------------------------------------------
    def _decay(self, minutes, asleep, scale=1.0, working=False):
        self.hunger = _clamp(self.hunger - 0.7 * minutes * scale)
        if asleep:
            self.energy = _clamp(self.energy + 6.0 * minutes)
        else:
            # thinking hard at the laptop tires her out about twice as fast as just sitting around
            self.energy = _clamp(self.energy - (0.8 if working else 0.35) * minutes * scale)
        drop = 0.35 + (0.4 if self.hunger < 25 else 0.0) + (0.2 if self.energy < 15 else 0.0)
        self.happy = _clamp(self.happy - drop * minutes * scale)

    def tick(self, seconds, activity):
        """Call regularly. Sleeping restores energy; everything else slowly drains."""
        self._decay(seconds / 60.0, asleep=(activity == "sleep"), working=(activity == "work"))

    @property
    def level(self):
        return 1 + self.xp // LEVEL_XP

    def add_xp(self, amount):
        """Returns True when she levelled up (you get a coin bonus)."""
        before = self.level
        self.xp += amount
        if self.level > before:
            self.coins += 5
            return True
        return False

    def mood_word(self):
        if self.hunger < 25:
            return "hungry"
        if self.energy < 20:
            return "sleepy"
        if self.happy < 30:
            return "sad"
        if self.happy > 80:
            return "delighted"
        return "fine"

    # ---- things you can do -----------------------------------------------------
    def pet_her(self):
        self.happy = _clamp(self.happy + 6)
        return self.add_xp(1)

    def play_reward(self):
        self.happy = _clamp(self.happy + 3)
        self.energy = _clamp(self.energy - 1)
        return self.add_xp(1)

    def task_reward(self):
        self.coins += 2
        self.happy = _clamp(self.happy + 4)
        self.energy = _clamp(self.energy - 3)          # every job costs a little energy
        return self.add_xp(2)

    def game_reward(self, score):
        coins = max(1, score // 2)
        self.coins += coins
        self.happy = _clamp(self.happy + 12)
        self.energy = _clamp(self.energy - 6)
        self.add_xp(4)
        return coins

    def daily_gift(self):
        """5 coins the first time you start her each day. Returns the coins (0 if already given)."""
        today = date.today().isoformat()
        if self.last_gift == today:
            return 0
        self.last_gift = today
        self.coins += 5
        return 5

    def feed(self, food_id):
        """Buy and eat a food. Returns (ok, message)."""
        label, price, gain = FOODS[food_id]
        if self.hunger > 96:
            return False, "I am full, thank you!"
        if self.coins < price:
            return False, f"You need {price} coins for that."
        self.coins -= price
        self.hunger = _clamp(self.hunger + gain["hunger"])
        self.happy = _clamp(self.happy + gain["happy"])
        self.add_xp(2)
        return True, f"{label}! Yum!"

    def buy_decor(self, item):
        label, price = DECOR[item]
        if item in self.bought:
            return False, "You already have that."
        if self.coins < price:
            return False, f"You need {price} coins."
        self.coins -= price
        self.bought.add(item)
        self.shown.add(item)
        self.happy = _clamp(self.happy + 8)
        return True, f"{label} is in the room now."

    def toggle_decor(self, item):
        if item in self.bought:
            self.shown.symmetric_difference_update({item})

    def buy_outfit(self, item):
        label, price = OUTFITS[item]
        if item in self.outfits:
            return False, "You already have that."
        if self.coins < price:
            return False, f"You need {price} coins."
        self.coins -= price
        self.outfits.add(item)
        self.worn = item
        self.happy = _clamp(self.happy + 10)
        return True, f"I love the {label.lower()}!"

    def wear(self, item):
        """Wear an outfit you own (or None to take it off)."""
        if item is None or item in self.outfits:
            self.worn = item

    # ---- memory ----------------------------------------------------------------
    _NAME = re.compile(r"\b(?:my name is|call me|i am called|i'm called)\s+([A-Za-z][A-Za-z '\-]{0,30})", re.I)
    _REMEMBER = re.compile(r"\bremember(?: that)?\s+(.{3,120})", re.I)

    def learn_from(self, text):
        """Pick up simple things you tell her. Returns a short reply if she learned something."""
        if re.search(r"\bforget (?:everything|all|what i told you)\b", text, re.I):
            self.owner, self.facts = "", []
            return "Okay, I have forgotten everything you told me."
        m = self._NAME.search(text)
        if m:
            name = re.split(r"[.,!?]| and ", m.group(1))[0].strip().title()
            if name:
                self.owner = name
                return f"Nice to meet you, {name}! I will remember your name."
        m = self._REMEMBER.search(text)
        if m:
            fact = m.group(1).strip(" .!")
            if fact and fact not in self.facts:
                self.facts = (self.facts + [fact])[-25:]
            return "Okay, I will remember that."
        return None

    def memory_prompt(self):
        """Text added to the system prompt so she knows who you are."""
        lines = []
        if self.owner:
            lines.append(f"The user's name is {self.owner}.")
        if self.facts:
            lines.append("Things the user asked you to remember: " + "; ".join(self.facts) + ".")
        lines.append(PERSONALITIES[self.personality])
        lines.append(f"Your current mood is {self.mood_word()}; you may mention it only if it fits.")
        return "\n" + " ".join(lines)
