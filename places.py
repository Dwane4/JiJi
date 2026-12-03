"""place.py - the meadow scene: sky, orb, field, HUD, particles, butterflies, tick loop."""
import functions as _fn
from functions import *
from character import CharactersMixin


class GardenField(CharactersMixin, tk.Canvas):
   """Chunky chibi meadow with Jiji, Lily, Oscar and his cart, and Alice."""

   def __init__(self, master, width=1280, height=480, on_gain=None, on_open_witch=None, get_code=None, get_topic=None):
       super().__init__(master, width=width, height=height,
                        highlightthickness=0, bg=DAY["sky"])
       self.W = max(320, width)
       self.H = max(160, height)
       self.on_gain = on_gain
       self.on_open_witch = on_open_witch
       self.get_code = get_code
       self.get_topic = get_topic
       self._shop_job = None
       # day / night is now a calm switch (tap the sun or moon) instead of a slow cycle
       self.L = 1.0
       self.target_L = 1.0
       self._pal_L = None
       self.stars_vis = None
       self.flies_vis = None
       self.orb_moon = None
       self.orb_xy = (self.W * 0.56, 46.0)
       self._orb_bob = 0.0
       self.sky_h = 100
       self.magic = False
       self.t = 0
       self.counts = {"bread": 0, "wish": 0, "fly": 0, "egg": 0}
       self.xp = 0
       self.level = 1
       self.toasts = []
       self.toast_id = 0
       self.particles = []
       self.butterflies = []
       self.birds = []
       self.ripples = []
       self.pond = (0, 0, 60, 30)
       self.tree_pos = []
       self.flower_pos = []
       self.rain_active = False
       self.rain_timer = 0
       self.jiji_job = None
       self.lily_job = None
       self.oscar_job = None
       self.oscar_q = queue.Queue()
       self.oscar_api_key = os.environ.get("GEMINI_API_KEY", "").strip()
       self._genai_client = None
       self._genai_client_key = None
       self.oscar_chat_win = None
       self.oscar_entry = None
       self.cart_open = False
       self.cart_items_drawn = False
       self.jiji_off = 0.0
       self.lily_off = 0.0
       self.jump = 0
       self.lily_hop = 0
       self.j_state = "idle"
       self.witch_x = None
       self.witch_y = 0
       self.witch_ids = {}
       self.boat_x = 0
       self.boat_dir = 1
       self.clouds = []
       self.flies = []
       self.trees = []
       self.bush_spots = []
       self._last_size = (0, 0)
       self.words = {
           "meow": self.paws,
           "jiji": self.jiji_party,
           "rain": self.rain_all,
           "bread": self.bread_rain,
           "leaf": self.leaf_storm,
           "witch": self.send_witch,
           "alice": self.send_witch,
           "night": self.go_night,
           "day": self.go_day,
           "magic": self.toggle_magic,
           "lily": self.lily_hearts,
           "wish": self.wish,
           "purr": self.purr,
           "egg": self.egg_pop,
           "read": lambda: self.jiji_idle("read"),
           "book": lambda: self.jiji_idle("read"),
           "groom": lambda: self.jiji_idle("lick"),
           "oscar": lambda: self.open_oscar_chat(),
       }
       self.rebuild(self.W, self.H)
       self.after(400, lambda: self.jiji_say("*flicks tail* Hello! Ready to run some code?"))
       self.tick()

   def is_phone(self):
       return self.W < 680

   def rebuild(self, new_w, new_h):
       new_w = max(320, int(new_w))
       new_h = max(150, int(new_h))
       if (new_w, new_h) == self._last_size:
           return
       self._last_size = (new_w, new_h)
       self.W = new_w
       self.H = new_h
       self.config(width=new_w, height=new_h)
       self.close_oscar_chat()
       self.delete("all")
       for lst in (self.clouds, self.flies, self.trees, self.bush_spots, self.particles,
                   self.butterflies, self.birds, self.toasts, self.ripples, self.tree_pos,
                   self.flower_pos):
           lst.clear()
       self.witch_x = None
       self.witch_ids = {}
       self.stars_vis = None
       self.flies_vis = None
       self.orb_moon = None
       self._orb_bob = 0.0
       self.cart_open = False
       self.cart_items_drawn = False
       self.build_field()
       self.build_hud()
       self.apply_palette(self.L)
       self.update_orb(self.L)
       self.update_hud()
       self.send_witch(start_x=int(self.W * 0.42))

   # ------------------------------------------------------ day / night ----
   def go_day(self):
       self.target_L = 1.0
       self.jiji_say("*squints* Sunny meadow! Even my whiskers look brighter.")
       self.burst(*self.orb_xy)

   def go_night(self):
       self.target_L = 0.0
       self.jiji_say("*twitches ears* Night & fireflies! My favorite time to prowl.")
       self.burst(*self.orb_xy)

   def tap_orb(self, _e=None):
       if self.target_L > 0.5:
           self.go_night()
       else:
           self.go_day()

   # ------------------------------------------------------- the meadow ----
   def build_field(self):
       W, H = self.W, self.H
       phone = self.is_phone()
       rnd = random.Random(19)
       sky_h = int(H * (0.20 if phone else 0.22))
       self.sky_h = sky_h
       pond_x0 = int(W * (0.76 if phone else 0.74))
       pond_y0 = int(H * (0.37 if phone else 0.34))

       cast = [(int(W * (0.26 if phone else 0.30)) + 18, int(H * (0.58 if phone else 0.54)) - 20, 78),
               (int(W * (0.76 if phone else 0.72)) - 8, int(H * (0.58 if phone else 0.54)) - 20, 72),
               (int(W * (0.50 if phone else 0.52)), int(H * (0.82 if phone else 0.80)) - 14, 80)]

       def free(x, y, pad=0):
           return all(abs(x - cx) > r + pad or abs(y - cy) > 52 + pad for cx, cy, r in cast)

       # ---- sky, stars, sun/moon, clouds
       self.create_rectangle(0, 0, W + 10, sky_h + 18, outline="", tags=("sky",))
       self.star_ids = []
       for _ in range(max(14, W // (24 if phone else 30))):
           sid = self.create_text(
               rnd.randint(12, W - 12), rnd.randint(8, max(14, sky_h - 8)),
               text="✦", fill="#fff8d6", font=("TkDefaultFont", rnd.choice([8, 10])),
               tags=("star",))
           self.star_ids.append(sid)
       self.tag_bind("star", "<Button-1>", self.star_click)
       self.orb_xy = (W * (0.62 if phone else 0.56), max(40, sky_h * 0.42))
       self.build_orb(*self.orb_xy)
       self.tag_bind("celestial", "<Button-1>", self.tap_orb)
       self.tag_bind("celestial", "<Enter>", lambda _e: self.config(cursor="hand2"))
       self.tag_bind("celestial", "<Leave>", lambda _e: self.config(cursor=""))
       for i in range(3 if phone else 5):
           cx = rnd.randint(50, max(90, W - 50))
           cy = rnd.randint(24, max(36, sky_h - 14))
           self._cloud(cx, cy, i)
           self.clouds.append(dict(x=cx, y=cy, v=rnd.uniform(0.18, 0.4)))
           self.tag_bind(f"cloud{i}", "<Button-1>", lambda _e, idx=i: self.cloud_click(idx))

       # ---- far hills, meadow, hill band with a crest line
       far = [-30, sky_h + 20]
       steps = 5 if phone else 8
       for k in range(steps + 1):
           far += [int((W + 60) * k / steps) - 30, sky_h - (30 if k % 2 == 0 else 8)]
       far += [W + 30, sky_h + 20]
       self.create_polygon(far, smooth=True, outline="", tags=("hill2",))
       self.create_rectangle(-4, sky_h - 4, W + 10, H + 10, outline="", tags=("meadow",))
       steps = 6 if phone else 10
       crest = []
       for k in range(steps + 1):
           crest += [int((W + 60) * k / steps) - 30, sky_h - (12 if k % 2 == 0 else -2)]
       band = [-30, sky_h + 6] + crest + [W + 30, sky_h + 6]
       for k in range(steps, -1, -1):
           band += [int((W + 60) * k / steps) - 30, sky_h + 24 + (5 if k % 2 else -3)]
       self.create_polygon(band, smooth=True, outline="", tags=("hill",))
       self.create_line(crest, smooth=True, fill=OUT, width=3, tags=("hill_edge",))
       for _ in range(max(9, W // 130)):
           px = rnd.randint(36, max(76, W - 36))
           py = rnd.randint(sky_h + 30, max(sky_h + 44, H - 20))
           rw = rnd.randint(38, 92)
           rh = rnd.randint(18, 36)
           self.create_oval(px - rw, py - rh, px + rw, py + rh, outline="", tags=("meadow_alt",))
       for _ in range(14 if phone else 30):
           tx_, ty_ = rnd.randint(14, max(40, W - 14)), rnd.randint(sky_h + 30, max(sky_h + 44, H - 10))
           if free(tx_, ty_):
               self._tuft(tx_, ty_)

       # ---- fence along the hill
       fence_y = sky_h + 12
       fence_x1 = int(W * 0.28)
       fence_x2 = int(W * 0.62)
       if fence_x2 > fence_x1 + 40:
           for yy in (fence_y - 6, fence_y + 3):
               self.create_line(fence_x1, yy, fence_x2, yy, fill=OUT, width=7, capstyle="round")
               self.create_line(fence_x1, yy, fence_x2, yy, fill="#c48a56", width=3, capstyle="round")
           for fx in range(fence_x1, fence_x2 + 1, 15):
               self.create_rectangle(fx - 3, fence_y - 13, fx + 3, fence_y + 9,
                                     fill="#e6b27a", outline=OUT, width=2)

       # ---- berry bushes
       for bi, (bx, by) in enumerate([(int(W * 0.62), sky_h + 42), (int(W * 0.85), sky_h + 52)]):
           self._bush(bx, by, f"bush{bi}")
           self.bush_spots.append((bx, by))
           self.tag_bind(f"bush{bi}", "<Button-1>", lambda _e, x=bx, y=by: (
               self.butterfly(x, y - 6),
               self.spark(x, y - 6, 5),
               self.jiji_say("*sniffs berries* Sweet wild bushes!")
           ))

       # ---- winding path with pebbles and specks
       path_pts = [
           -20, int(H * 0.76),
           int(W * 0.24), int(H * 0.65),
           int(W * 0.50), int(H * 0.78),
           int(W * 0.78), int(H * 0.62),
           W + 20, int(H * 0.68),
       ]
       self.create_line(path_pts, smooth=True, width=32 if phone else 38, capstyle="round", tags=("path_edge",))
       self.create_line(path_pts, smooth=True, width=22 if phone else 27, capstyle="round", tags=("path",))
       for sx_frac, sy_frac in ((0.10, 0.72), (0.20, 0.67), (0.35, 0.70), (0.44, 0.75),
                                (0.62, 0.72), (0.72, 0.66), (0.86, 0.65), (0.94, 0.67)):
           stx, sty = int(W * sx_frac), int(H * sy_frac)
           self.create_oval(stx - 8, sty - 4, stx + 8, sty + 4, fill="#dfe3e8", outline=OUT, width=2)
           self.create_oval(stx - 4, sty - 3, stx, sty - 1, fill="#ffffff", outline="")
       for k in range(26 if not phone else 14):
           sx, sy = int(W * rnd.uniform(0.02, 0.98)), 0
           sy = int(H * (0.70 + 0.06 * math.sin(sx / max(1, W) * 9) + rnd.uniform(-0.03, 0.03)))
           self.create_oval(sx - 2, sy - 1, sx + 2, sy + 1, outline="", tags=("path_edge",))

       # ---- signpost
       sgx = int(W * 0.40)
       sgy = int(H * 0.68)
       self.create_oval(sgx - 10, sgy + 1, sgx + 12, sgy + 8, outline="", tags=("shadow",))
       self.create_rectangle(sgx - 3, sgy - 26, sgx + 3, sgy + 4, fill="#8a5a2b", outline=OUT, width=3, tags=("sign",))
       for (y1, y2, col) in ((-24, -13, "#e6a85c"),):
           self.create_polygon(sgx - 15, sgy + y1, sgx + 13, sgy + y1, sgx + 20, sgy + (y1 + y2) // 2,
                               sgx + 13, sgy + y2, sgx - 15, sgy + y2,
                               fill=col, outline=OUT, width=3, joinstyle="round", tags=("sign",))
       self.create_text(sgx - 1, sgy - 18, text="→", fill=OUT, font=("TkDefaultFont", 8, "bold"), tags=("sign",))
       self.tag_bind("sign", "<Button-1>", lambda _e: self.jiji_say("<- Bakery | Pond ->"))

       # ---- well, bakery, pond
       self._well(int(W * 0.20), int(H * 0.36))
       self._pond(pond_x0, pond_y0, phone)
       tree_spots = (
           [(int(W * 0.14), sky_h + 44), (int(W * 0.88), H - 48)]
           if phone
           else [(int(W * 0.28), sky_h + 32), (int(W * 0.48), sky_h + 26),
                 (int(W * 0.08), H - 56), (int(W * 0.91), H - 62), (int(W * 0.62), sky_h + 36)]
       )
       back = [(i, p) for i, p in enumerate(tree_spots) if p[1] < H * 0.5]
       front = [(i, p) for i, p in enumerate(tree_spots) if p[1] >= H * 0.5]
       for i, (tx, ty) in back:
           self._tree(tx, ty, i, rnd)
       self._bakery(int(W * (0.04 if phone else 0.08)), sky_h + (76 if phone else 88))

       # ---- egg nest
       ex = int(W * (0.50 if phone else 0.52))
       ey = int(H * (0.56 if phone else 0.50))
       self.egg_xy = (ex, ey)
       self.create_oval(ex - 17, ey - 6, ex + 17, ey + 8, fill="#b07a45", outline=OUT, width=3)
       for k in range(-2, 3):
           self.create_line(ex + k * 6 - 3, ey + 1, ex + k * 6 + 3, ey - 3, fill="#e6c07a", width=2, capstyle="round")
       self.create_oval(ex - 10, ey - 25, ex + 10, ey - 1, fill="#ff9ecb", outline=OUT, width=3, tags=("egg",))
       for dx, dy in ((-3, -17), (3, -10), (-3, -7)):
           self.create_oval(ex + dx - 2, ey + dy - 2, ex + dx + 2, ey + dy + 2, fill="white", outline="", tags=("egg",))
       self.create_oval(ex - 7, ey - 22, ex - 4, ey - 17, fill="#ffd0e6", outline="", tags=("egg",))
       self.tag_bind("egg", "<Button-1>", lambda _e: self.egg_pop())

       # ---- mushrooms, rocks, flowers
       for _ in range(5 if phone else 8):
           mx = rnd.randint(24, max(60, W - 24))
           my = rnd.randint(sky_h + 30, max(sky_h + 44, H - 18))
           if (abs(mx - ex) < 34 and abs(my - ey) < 34) or not free(mx, my):
               continue
           self._mushroom(mx, my)
       for k in range(4 if phone else 7):
           rx = rnd.randint(30, max(60, W - 30))
           ry = rnd.randint(sky_h + 40, max(sky_h + 54, H - 20))
           if free(rx, ry):
               self._rock(rx, ry, rnd.uniform(0.8, 1.3))
       for i in range(12 if phone else 18):
           fx = rnd.randint(int(W * 0.10), max(int(W * 0.20), int(W * 0.90)))
           fy = rnd.randint(sky_h + 42, max(sky_h + 56, H - 20))
           if (abs(fx - ex) < 30 and abs(fy - ey) < 30) or not free(fx, fy):
               continue
           self._flower(fx, fy, i, rnd.choice(FLOWER_COLORS))
           self.flower_pos.append((fx, fy))

       # ---- the cats
       self.build_lily(int(W * (0.76 if phone else 0.72)), int(H * (0.58 if phone else 0.54)))
       self.build_jiji(int(W * (0.26 if phone else 0.30)), int(H * (0.58 if phone else 0.54)))
       self._oscar(W, H, phone)

       # ---- front trees, petals, fireflies
       for i, (tx, ty) in front:
           self._tree(tx, ty, i, rnd)
       for _ in range(16):
           fx = rnd.randint(24, max(60, W - 24))
           fy = rnd.randint(sky_h + 14, max(sky_h + 32, H - 18))
           fid = self.create_oval(fx - 3, fy - 3, fx + 3, fy + 3, fill="#f9f871",
                                  outline="#fff6a8", width=2, tags=("firefly",))
           self.flies.append(dict(id=fid, x=fx, y=fy, vx=0.0, vy=0.0))
       self.tag_bind("firefly", "<Button-1>", self.firefly_click)

   # ---- little scenery pieces -------------------------------------------
   def _cloud(self, cx, cy, i):
       tg = ("cloud", f"cloud{i}")
       bumps = ((-20, 3, 13), (-6, -5, 16), (10, -2, 14), (22, 4, 11))
       for dx, dy, r in bumps:
           self.create_oval(cx + dx - r, cy + dy - r * 0.8, cx + dx + r, cy + dy + r * 0.8,
                            outline=OUT, width=3, tags=tg)
       self.create_oval(cx - 30, cy + 1, cx + 32, cy + 14, outline=OUT, width=3, tags=tg)
       for dx, dy, r in bumps:
           self.create_oval(cx + dx - r + 2, cy + dy - r * 0.8 + 2, cx + dx + r - 2, cy + dy + r * 0.8 - 2,
                            outline="", tags=tg)
       self.create_oval(cx - 28, cy + 3, cx + 30, cy + 12, outline="", tags=tg)

   def _tuft(self, gx, gy):
       for dx, h, tilt in ((-3.5, 6, -2), (0, 9, 0), (3.5, 6, 2)):
           self.create_line(gx + dx, gy, gx + dx + tilt, gy - h, fill=DAY["blade"], width=2,
                            capstyle="round", tags=("blade",))

   def _rock(self, rx, ry, s):
       self.create_oval(rx - 14 * s, ry + 3 * s, rx + 15 * s, ry + 10 * s, outline="", tags=("shadow",))
       self.create_oval(rx - 12 * s, ry - 8 * s, rx + 12 * s, ry + 6 * s, fill="#aab2bd", outline=OUT, width=3)
       self.create_oval(rx - 7 * s, ry - 6 * s, rx + 1 * s, ry - 1 * s, fill="#d3d9e0", outline="")

   def _mushroom(self, mx, my):
       self.create_oval(mx - 7, my + 1, mx + 7, my + 5, outline="", tags=("shadow",))
       self.create_rectangle(mx - 3, my - 5, mx + 3, my + 3, fill="#f8edeb", outline=OUT, width=2)
       self.create_arc(mx - 9, my - 15, mx + 9, my + 1, start=0, extent=180, style="chord",
                       fill="#e63946", outline=OUT, width=2)
       for dx, dy in ((-4, -8), (2, -10), (5, -6)):
           self.create_oval(mx + dx - 1.5, my + dy - 1.5, mx + dx + 1.5, my + dy + 1.5, fill="white", outline="")

   def _flower(self, fx, fy, i, col):
       tg = (f"fl{i}",)
       self.create_line(fx, fy + 2, fx, fy + 11, fill=DAY["blade"], width=2, tags=("blade",) + tg)
       self.create_oval(fx, fy + 6, fx + 6, fy + 9, fill=DAY["blade"], outline="", tags=("blade",) + tg)
       for k in range(5):
           a = math.radians(90 + 72 * k)
           px, py = fx + math.cos(a) * 4.4, fy - math.sin(a) * 4.4
           self.create_oval(px - 3.3, py - 3.3, px + 3.3, py + 3.3, fill=col, outline=OUT, width=2,
                            tags=tg + (f"fl{i}p",))
       self.create_oval(fx - 2.6, fy - 2.6, fx + 2.6, fy + 2.6, fill="#f9c74f", outline=OUT, width=1, tags=tg)
       self.tag_bind(f"fl{i}", "<Button-1>", lambda _e, h=f"fl{i}p", x=fx, y=fy: self.flower_click(h, x, y))

   def _bush(self, bx, by, btag):
       self.create_oval(bx - 22, by + 3, bx + 22, by + 13, outline="", tags=("shadow", btag))
       for dx, dy, r in ((-10, 0, 11), (10, 0, 11), (0, -6, 13)):
           self.create_oval(bx + dx - r, by + dy - r * 0.8, bx + dx + r, by + dy + r * 0.8,
                            fill="#2d8a57", outline=OUT, width=3, tags=(btag,))
       for dx, dy, r in ((-10, 0, 11), (10, 0, 11), (0, -6, 13)):
           self.create_oval(bx + dx - r + 2, by + dy - r * 0.8 + 2, bx + dx + r - 2, by + dy + r * 0.8 - 2,
                            fill="#2d8a57", outline="", tags=(btag,))
       self.create_oval(bx - 9, by - 13, bx + 4, by - 5, fill="#52b788", outline="", tags=(btag,))
       for dx, dy, col in ((-8, 0, "#ff5d8f"), (7, -2, "#ffd166"), (0, 4, "#ff5d8f"), (12, 3, "#ff5d8f")):
           self.create_oval(bx + dx - 2.5, by + dy - 2.5, bx + dx + 2.5, by + dy + 2.5, fill=col,
                            outline=OUT, width=1, tags=(btag,))

   def _tree(self, tx, ty, i, rnd):
       tg = (f"tree{i}",)
       ct = ("tree", f"tree{i}", f"canopy{i}")
       self.create_oval(tx - 28, ty + 10, tx + 28, ty + 25, outline="", tags=("shadow",) + tg)
       self.create_polygon(tx - 7, ty + 16, tx - 4, ty - 10, tx + 4, ty - 10, tx + 7, ty + 16,
                           fill="#8a5a35", outline=OUT, width=3, tags=tg)
       self.create_line(tx - 1, ty - 4, tx - 2, ty + 12, fill="#a8764a", width=2, tags=tg)
       blobs = ((tx, ty - 24, 25, 21), (tx - 17, ty - 16, 15, 13), (tx + 17, ty - 16, 15, 13))
       for cx, cy, rx, ry in blobs:
           self.create_oval(cx - rx, cy - ry, cx + rx, cy + ry, outline=OUT, width=3, tags=ct)
       for cx, cy, rx, ry in blobs:
           self.create_oval(cx - rx + 2, cy - ry + 2, cx + rx - 2, cy + ry - 2, outline="", tags=ct)
       self.create_oval(tx - 17, ty - 40, tx + 3, ty - 28, outline="", tags=("tree_hi", f"tree{i}", f"canopy{i}"))
       for fx, fy in ((-12, -20), (11, -14), (0, -31), (-22, -12), (22, -11)):
           self.create_oval(tx + fx - 3, ty + fy - 3, tx + fx + 3, ty + fy + 3, fill="#ef476f",
                            outline=OUT, width=1, tags=(f"tree{i}", f"canopy{i}"))
           self.create_oval(tx + fx - 1.6, ty + fy - 2, tx + fx - 0.4, ty + fy - 0.8, fill="white",
                            outline="", tags=(f"tree{i}", f"canopy{i}"))
       self.trees.append(dict(ph=rnd.random() * 6, off=0.0))
       self.tree_pos.append((tx, ty))
       self.tag_bind(f"tree{i}", "<Button-1>", lambda e, x=tx, y=ty: (
           self.leaves(x, y - 24, 10),
           self.jiji_say("*perks ears* Leaf rustle! Something is hiding in the canopy.")
       ))

   def _well(self, wx0, wy0):
       W_ = ("well",)
       self.create_oval(wx0 - 22, wy0 + 4, wx0 + 22, wy0 + 17, outline="", tags=("shadow",) + W_)
       self.create_rectangle(wx0 - 16, wy0 - 6, wx0 + 16, wy0 + 9, fill="#a3acbd", outline=OUT, width=3, tags=W_)
       for k in range(-2, 3):
           self.create_line(wx0 + k * 6, wy0 - 5, wx0 + k * 6, wy0 + 8, fill="#7e889c", width=1, tags=W_)
       self.create_line(wx0 - 16, wy0 + 1, wx0 + 16, wy0 + 1, fill=OUT, width=2, tags=W_)
       for sx in (-12, 12):
           self.create_line(wx0 + sx, wy0 - 6, wx0 + sx, wy0 - 24, fill=OUT, width=7, tags=W_)
           self.create_line(wx0 + sx, wy0 - 6, wx0 + sx, wy0 - 24, fill="#8a5a2b", width=3, tags=W_)
       self.create_line(wx0, wy0 - 21, wx0, wy0 - 9, fill=OUT, width=2, tags=W_)
       self.create_rectangle(wx0 - 4, wy0 - 11, wx0 + 4, wy0 - 3, fill="#c98a4b", outline=OUT, width=2, tags=W_)
       self.create_polygon(wx0 - 21, wy0 - 22, wx0, wy0 - 38, wx0 + 21, wy0 - 22, fill="#d64550",
                           outline=OUT, width=3, joinstyle="round", tags=W_)
       self.create_polygon(wx0 - 13, wy0 - 25, wx0, wy0 - 35, wx0 - 4, wy0 - 25, fill="#ff7a85", outline="", tags=W_)
       self.tag_bind("well", "<Button-1>", lambda _e: self.wish())

   def _pond(self, pond_x0, pond_y0, phone):
       pw = min(138 if phone else 170, max(64, int(self.W * (0.18 if phone else 0.13))))
       ph = min(46 if phone else 62, max(28, int(self.H * 0.10)))
       self.pond = (pond_x0, pond_y0, pw, ph)
       self.create_oval(pond_x0 - pw - 7, pond_y0 - ph - 5, pond_x0 + pw + 7, pond_y0 + ph + 6,
                        outline="", tags=("shadow",))
       self.create_oval(pond_x0 - pw, pond_y0 - ph, pond_x0 + pw, pond_y0 + ph,
                        outline=OUT, width=4, tags=("water",))
       self.create_arc(pond_x0 - pw + 12, pond_y0 - ph + 8, pond_x0 + pw - 12, pond_y0 + ph - 8,
                       start=150, extent=55, style="arc", outline="#ffffff", width=3)
       self.create_line(pond_x0 - pw + 16, pond_y0 - 6, pond_x0 + pw - 16, pond_y0 - 6,
                        smooth=True, width=2, tags=("wave",))
       self.create_line(pond_x0 - pw + 24, pond_y0 + 11, pond_x0 + pw - 24, pond_y0 + 11,
                        smooth=True, width=2, tags=("wave",))
       for k in range(9):
           a = math.radians(200 + k * 18)
           rx, ry = pond_x0 + math.cos(a) * (pw + 2), pond_y0 - math.sin(a) * (ph + 1)
           self.create_oval(rx - 6, ry - 4, rx + 6, ry + 4, fill="#aab2bd", outline=OUT, width=2)
       for ldx, ldy in ((-pw + 30, 12), (pw - 34, -10), (-pw + 52, -18)):
           lx_p, ly_p = pond_x0 + ldx, pond_y0 + ldy
           self.create_oval(lx_p - 9, ly_p - 5, lx_p + 9, ly_p + 5, fill="#52b788", outline=OUT, width=2)
           self.create_polygon(lx_p, ly_p, lx_p + 9, ly_p - 3, lx_p + 9, ly_p + 1, fill="#3d9c6b", outline="")
           self.create_oval(lx_p - 3.5, ly_p - 4, lx_p + 3.5, ly_p + 1.5, fill="#ff8fab", outline=OUT, width=1)
       for rx, ry in ((pond_x0 - pw + 6, pond_y0 - ph + 8), (pond_x0 + pw - 8, pond_y0 + ph - 6)):
           for dx in (-3, 0, 3):
               self.create_line(rx + dx, ry, rx + dx * 1.5, ry - 14, fill="#2d6a4f", width=2)
           for dx in (-3, 3):
               self.create_oval(rx + dx * 1.5 - 2.4, ry - 18, rx + dx * 1.5 + 2.4, ry - 9, fill="#8a5a2b",
                                outline=OUT, width=1)
       # rubber duck
       dx0, dy0 = pond_x0 - pw * 0.42, pond_y0 + ph * 0.28
       self.create_oval(dx0 - 8, dy0 - 4, dx0 + 8, dy0 + 5, fill="#ffd23f", outline=OUT, width=2)
       self.create_oval(dx0 + 1, dy0 - 11, dx0 + 11, dy0 - 1, fill="#ffd23f", outline=OUT, width=2)
       self.create_polygon(dx0 + 10, dy0 - 7, dx0 + 15, dy0 - 5, dx0 + 10, dy0 - 3, fill="#ff9f1c", outline=OUT, width=1)
       self.create_oval(dx0 + 6, dy0 - 8, dx0 + 8, dy0 - 6, fill=OUT, outline="")
       # sailboat
       self.boat_x = pond_x0 - 8
       self.boat_dir = 1
       by = pond_y0 + 2
       bx = self.boat_x
       self.create_polygon(bx - 14, by, bx + 14, by, bx + 10, by + 8, bx - 10, by + 8,
                           fill="#c0652f", outline=OUT, width=3, tags=("boat",))
       self.create_line(bx, by, bx, by - 24, fill=OUT, width=3, tags=("boat",))
       self.create_polygon(bx + 2, by - 21, bx + 2, by - 3, bx + 16, by - 3,
                           outline=OUT, width=2, tags=("boat", "sail"))
       self.create_polygon(bx, by - 24, bx - 8, by - 22, bx, by - 19, fill="#ef476f", outline=OUT, width=1, tags=("boat",))
       self.tag_bind("boat", "<Button-1>", lambda e: (
           self.jiji_say("*swishes tail* Ahoy! Catching a cool pond breeze!"),
           self.spark(e.x, e.y, 6)
       ))

   def _bakery(self, bx0, by0):
       self.chimney = (bx0 + 46, by0 - 66)
       B = ("bakery",)
       self.create_oval(bx0 - 8, by0 - 5, bx0 + 78, by0 + 11, outline="", tags=("shadow",))
       self.create_rectangle(bx0 + 40, by0 - 66, bx0 + 52, by0 - 38, fill="#b5343a", outline=OUT, width=3)
       self.create_rectangle(bx0 + 37, by0 - 70, bx0 + 55, by0 - 63, fill="#7a0b14", outline=OUT, width=3)
       self.create_rectangle(bx0, by0 - 38, bx0 + 68, by0, fill="#f6cb65", outline=OUT, width=3, tags=B)
       for k in (1, 2, 3):
           self.create_line(bx0 + k * 17, by0 - 36, bx0 + k * 17, by0 - 2, fill="#e0b04a", width=1, tags=B)
       self.create_rectangle(bx0 - 2, by0 - 4, bx0 + 70, by0 + 1, fill="#b9a58a", outline=OUT, width=2, tags=B)
       self.create_polygon(bx0 - 9, by0 - 37, bx0 + 34, by0 - 70, bx0 + 77, by0 - 37, fill="#e63946",
                           outline=OUT, width=3, joinstyle="round", tags=B)
       self.create_polygon(bx0 + 4, by0 - 40, bx0 + 34, by0 - 63, bx0 + 20, by0 - 40, fill="#ff6b6b", outline="", tags=B)
       self.create_oval(bx0 + 28, by0 - 58, bx0 + 40, by0 - 46, fill="#fff3b0", outline=OUT, width=2, tags=B)
       self.create_rectangle(bx0 + 40, by0 - 22, bx0 + 57, by0, fill="#8a5a2b", outline=OUT, width=3, tags=B)
       self.create_oval(bx0 + 51, by0 - 12, bx0 + 55, by0 - 8, fill=GOLD, outline=OUT, width=1, tags=B)
       self.create_rectangle(bx0 + 8, by0 - 26, bx0 + 28, by0 - 12, outline=OUT, width=3, tags=("bwindow", "win_glow"))
       self.create_line(bx0 + 18, by0 - 26, bx0 + 18, by0 - 12, fill=OUT, width=2, tags=("bwindow",))
       self.create_line(bx0 + 8, by0 - 19, bx0 + 28, by0 - 19, fill=OUT, width=2, tags=("bwindow",))
       for si in range(4):
           sx1 = bx0 + 6 + si * 6
           col = "#ff595e" if si % 2 == 0 else "#ffffff"
           self.create_rectangle(sx1, by0 - 31, sx1 + 6, by0 - 25, fill=col, outline=OUT, width=1, tags=B)
       self.create_rectangle(bx0 + 6, by0 - 12, bx0 + 30, by0 - 7, fill="#8a5a2b", outline=OUT, width=2)
       for fx, col in ((bx0 + 11, "#ff8fab"), (bx0 + 18, "#ffd166"), (bx0 + 25, "#ff8fab")):
           self.create_oval(fx - 3, by0 - 16, fx + 3, by0 - 10, fill=col, outline=OUT, width=1)
       self.create_line(bx0 + 60, by0 - 20, bx0 + 66, by0 - 20, fill=OUT, width=2)
       self.create_oval(bx0 + 60, by0 - 17, bx0 + 68, by0 - 9, fill="#f4a259", outline=OUT, width=2)
       outlined(self, bx0 + 34, by0 - 45, "BAKERY", 6, "white", anchor="center", tags=B, thick=1)
       self.tag_bind("bakery", "<Button-1>", self.bakery_click)
       self.tag_bind("bwindow", "<Button-1>", self.window_click)

   def _oscar(self, W, H, phone):
       # Oscar + interactive cart
       ox = int(W * (0.52 if not phone else 0.50))
       oy = int(H * 0.80 if not phone else H * 0.82)
       self.ox, self.oy = ox, oy
       O = ("oscar",)
       C = ("oscar_cart",)
       self.create_oval(ox - 48, oy, ox + 56, oy + 10, outline="", tags=O + C + ("shadow",))
       self.create_rectangle(ox + 10, oy - 26, ox + 54, oy - 6, fill="#a0522d", outline=OUT, width=3, tags=C)
       self.create_line(ox + 10, oy - 16, ox + 54, oy - 16, fill="#6f3718", width=2, tags=C)
       self.create_line(ox + 12, oy - 26, ox + 12, oy - 44, fill="#5e4a33", width=3, tags=C)
       self.create_line(ox + 52, oy - 26, ox + 52, oy - 44, fill="#5e4a33", width=3, tags=C)
       self.create_arc(ox + 6, oy - 54, ox + 58, oy - 30, start=0, extent=180,
                       style="chord", fill="#f4e3b2", outline=OUT, width=2, tags=C)
       self.create_arc(ox + 18, oy - 54, ox + 46, oy - 30, start=0, extent=180,
                       style="chord", fill="#e76f51", outline=OUT, width=1, tags=C)
       self.create_oval(ox + 16, oy - 33, ox + 24, oy - 25, fill="#4cc9f0", outline=OUT, width=1, tags=C)
       self.create_oval(ox + 26, oy - 32, ox + 33, oy - 25, fill="#ff8fab", outline=OUT, width=1, tags=C)
       self.create_rectangle(ox + 36, oy - 31, ox + 48, oy - 26, fill="#fff3b0", outline=OUT, width=1, tags=C)
       self.create_line(ox + 54, oy - 40, ox + 60, oy - 34, fill=OUT, width=2, tags=C)
       self.create_oval(ox + 57, oy - 34, ox + 64, oy - 25, fill="#ffd166", outline=OUT, width=2, tags=C)
       self.create_oval(ox + 22, oy - 12, ox + 40, oy + 6, fill="#5e4a33", outline=OUT, width=2, tags=C)
       self.create_oval(ox + 27, oy - 7, ox + 35, oy + 1, fill="#c9a97a", outline=OUT, width=1, tags=C)
       self.create_line(ox + 10, oy - 14, ox - 6, oy - 16, fill=OUT, width=3, tags=C)
       outlined(self, ox + 32, oy + 16, "CART", 7, GOLD, anchor="center", tags=C, thick=1)

       _tp = (ox - 14, oy - 4, ox - 30, oy - 4, ox - 36, oy - 16, ox - 28, oy - 28)
       self.oscar_tail_ids = [
           self.create_line(*_tp, smooth=True, fill=OUT, width=10, capstyle="round", tags=O),
           self.create_line(*_tp, smooth=True, fill="#f4a259", width=6, capstyle="round", tags=O),
           self.create_line(*_tp, smooth=True, fill="#d9822b", width=2, capstyle="round", tags=O),
       ]
       self._osc_off = 0.0
       self._osc_blink = False
       self.create_oval(ox - 24, oy - 30, ox - 12, oy - 10, fill="#8a5a2b", outline=OUT, width=2, tags=O)
       self.create_oval(ox - 17, oy - 32, ox + 9, oy + 2, fill="#2a9d8f", outline=OUT, width=3, tags=O)
       self.create_rectangle(ox - 10, oy - 28, ox + 3, oy - 4, fill="#6f4518", outline=OUT, width=1, tags=O)
       self.create_oval(ox - 13, oy - 33, ox + 7, oy - 25, fill="#e63946", outline=OUT, width=2, tags=O)
       self.create_polygon(ox + 1, oy - 27, ox + 8, oy - 16, ox + 2, oy - 14, fill="#e63946", outline=OUT, width=1, tags=O)
       self._draw_cat_head(ox - 2, oy - 41, 0.85, O + ("oscar_head",), eye_tag="oscar_eye")
       self.create_oval(ox - 6, oy - 32, ox + 2, oy - 27, fill=GOLD, outline=OUT, width=2, tags=O + ("oscar_head",))
       self.create_oval(ox - 3, oy - 30, ox - 1, oy - 28, fill="white", outline="", tags=O + ("oscar_head",))
       outlined(self, ox - 4, oy + 16, "Oscar", 8, SKY_ACCENT, anchor="center", tags=O, thick=1)
       self.tag_bind("oscar", "<Button-1>", self._oscar_clicked)
       self.tag_bind("oscar", "<Double-Button-1>", lambda _e: self.prompt_api_key("Update key: "))
       self.tag_bind("oscar_cart", "<Button-1>", self._cart_clicked)

   def build_orb(self, cx, cy):
       M, S = ("moon", "celestial"), ("sun", "celestial")
       self.create_oval(cx - 38, cy - 38, cx + 38, cy + 38, outline="", tags=M + ("moonglow",))
       self.create_oval(cx - 21, cy - 21, cx + 21, cy + 21, fill="#fff3b0", outline=OUT, width=3, tags=M)
       for dx, dy, r in ((-10, -8, 3.5), (9, 7, 4.5), (5, -13, 2.5)):
           self.create_oval(cx + dx - r, cy + dy - r, cx + dx + r, cy + dy + r, fill="#f0db86", outline="", tags=M)
       self.face(cx, cy, M, sleepy=True)
       self.create_oval(cx - 46, cy - 46, cx + 46, cy + 46, outline="", tags=S + ("sunglow",))
       for k in range(10):
           a = k * math.pi / 5
           p = []
           for r, da in ((24, -0.2), (37, 0), (24, 0.2)):
               p += [cx + r * math.cos(a + da), cy + r * math.sin(a + da)]
           self.create_polygon(p, fill="#ffb703", outline=OUT, width=3, joinstyle="round", tags=S)
       self.create_oval(cx - 23, cy - 23, cx + 23, cy + 23, fill="#ffd23f", outline=OUT, width=3, tags=S)
       self.create_arc(cx - 17, cy - 17, cx - 4, cy - 4, start=100, extent=70, style="arc",
                       outline="#fff6bf", width=3, tags=S)
       self.face(cx, cy, S, sleepy=False)

   def face(self, cx, cy, tags, sleepy):
       for s in (-1, 1):
           if sleepy:
               self.create_arc(cx + s * 8 - 3.5, cy - 5, cx + s * 8 + 3.5, cy + 1,
                               start=20, extent=140, style="arc", outline=OUT, width=2, tags=tags)
           else:
               self.create_oval(cx + s * 8 - 2.2, cy - 5, cx + s * 8 + 2.2, cy + 0.5,
                                fill=OUT, outline="", tags=tags)
           self.create_oval(cx + s * 14 - 3.5, cy + 1, cx + s * 14 + 3.5, cy + 6, fill="#ff9aa2",
                            outline="", tags=tags)
       self.create_arc(cx - 4, cy, cx + 4, cy + 8, start=200, extent=140,
                       style="arc", outline=OUT, width=2, tags=tags)

   def build_hud(self):
       W = self.W
       phone = self.is_phone()
       H = ("hud",)
       pw = 196 if phone else 252
       rrect(self, 5, 6, pw + 2, 54, 14, fill="#1d3a22", outline="", tags=H)
       rrect(self, 4, 4, pw, 50, 14, fill="#2f6b3a", outline=OUT, width=4, tags=H)
       rrect(self, 8, 8, pw - 4, 46, 10, fill="#3f8a4a", outline="", tags=H)
       # Jiji medallion
       self.create_oval(9, 8, 49, 48, fill=GOLD, outline=OUT, width=3, tags=H)
       for s in (-1, 1):
           self.create_polygon(29 + s * 13, 21, 29 + s * 12, 9, 29 + s * 4, 15,
                               fill="#2b2b3e", outline=OUT, width=2, tags=H)
       self.create_oval(13, 13, 45, 44, fill="#2b2b3e", outline=OUT, width=2, tags=H)
       for ex in (23, 35):
           self.create_oval(ex - 3.5, 25, ex + 3.5, 33, fill="#ffe27a", outline="", tags=H)
           self.create_oval(ex - 1.2, 26, ex + 1.2, 32, fill=OUT, outline="", tags=H)
       self.create_polygon(27, 35, 31, 35, 29, 38, fill="#ff9aa2", outline="", tags=H)
       title_txt = "Jiji Garden" if phone else "Jiji's Code Garden"
       outlined(self, 56, 9, title_txt, 11, "white", tags=("hud", "title"), thick=2)
       # XP bar in the same style as the game's health bar: dark track, white cap, green fill
       bar_x0 = 56
       bar_x1 = pw - 48
       self._bar_coords = (bar_x0 + 9, 31, bar_x1, 43)
       rrect(self, bar_x0 - 2, 29, bar_x1 + 2, 45, 6, fill="#2c3036", outline=OUT, width=3, tags=H)
       self.create_rectangle(bar_x0 + 1, 32, bar_x0 + 8, 42, fill="#f1f5f1", outline="", tags=H)
       self.xpbar = self.create_rectangle(bar_x0 + 10, 32, bar_x0 + 10, 42, fill="#27d913", outline="", tags=H)
       self.xpshine = self.create_rectangle(bar_x0 + 10, 33, bar_x0 + 10, 36, fill="#9dff8a", outline="", tags=H)
       # level badge
       bx, by = pw - 25, 29
       self.create_oval(bx - 19, by - 19, bx + 19, by + 19, fill=OUT, outline="", tags=H)
       self.create_oval(bx - 17, by - 17, bx + 17, by + 17, fill=GOLD, outline=OUT, width=3, tags=H)
       self.create_oval(bx - 12, by - 12, bx + 12, by + 12, fill="#ffb703", outline="#fff0a8", width=2, tags=H)
       outlined(self, bx, by, f"Lv.{self.level}", 7, "white", anchor="center", tags=("hud", "lvl"), thick=1)
       self.tag_bind("title", "<Button-1>", lambda _e: self.jiji_say("*flicks tail* Meow! Ready when you are."))
       # resource chips with little icons
       chip_w = 54 if phone else 80
       gap = 5 if phone else 7
       x = W - 8
       row_y = 58 if phone else 8
       for key, col in (("bread", "#d08c3c"), ("wish", "#4cc9f0"), ("fly", "#d9ed3a"), ("egg", "#ff9ecb")):
           x1 = x - chip_w
           if x1 < 8:
               break
           rrect(self, x1 + 1, row_y + 3, x + 1, row_y + 29, 10, fill="#1d3a22", outline="", tags=H)
           rrect(self, x1, row_y, x, row_y + 26, 10, fill="#3f8a4a", outline=OUT, width=3, tags=H)
           rrect(self, x1 + 3, row_y + 3, x - 3, row_y + 12, 6, fill="#57a862", outline="", tags=H)
           self.create_oval(x1 + 5, row_y + 4, x1 + 23, row_y + 22, fill="#fff8e1", outline=OUT, width=2, tags=H)
           self._chip_icon(key, col, x1 + 14, row_y + 13, H)
           outlined(self, x - 8, row_y + 13, str(self.counts[key]), 10, "white",
                    anchor="e", tags=("hud", f"hud_{key}"), thick=1)
           x = x1 - gap

   def _chip_icon(self, key, col, cx, cy, tg):
       if key == "bread":
           self.create_oval(cx - 6, cy - 3.5, cx + 6, cy + 4.5, fill=col, outline=OUT, width=1, tags=tg)
           for dx in (-2.5, 1, 4):
               self.create_line(cx + dx - 1, cy - 2, cx + dx + 1, cy + 2, fill="#f0c27a", width=1, tags=tg)
       elif key == "wish":
           self.create_polygon(cx, cy - 7, cx + 2.5, cy - 2.5, cx + 7, cy, cx + 2.5, cy + 2.5, cx, cy + 7,
                               cx - 2.5, cy + 2.5, cx - 7, cy, cx - 2.5, cy - 2.5,
                               fill=col, outline=OUT, width=1, tags=tg)
       elif key == "fly":
           for s in (-1, 1):
               self.create_oval(cx + s * 4 - 3, cy - 6, cx + s * 4 + 3, cy, fill="white", outline=OUT, width=1, tags=tg)
           self.create_oval(cx - 3.5, cy - 3, cx + 3.5, cy + 6, fill=col, outline=OUT, width=1, tags=tg)
       else:
           self.create_oval(cx - 4.5, cy - 7, cx + 4.5, cy + 6, fill=col, outline=OUT, width=1, tags=tg)
           for dx, dy in ((-1.5, -2), (1.5, 1)):
               self.create_oval(cx + dx - 1, cy + dy - 1, cx + dx + 1, cy + dy + 1, fill="white", outline="", tags=tg)

   def ambient(self, L):
       if L > 0.5 and self.t % 16 == 0 and len(self.particles) < 70:
           x = random.randint(8, max(20, self.W - 8))
           y = random.randint(int(self.H * 0.35), max(int(self.H * 0.4), self.H - 12))
           r = random.choice((1.5, 2, 2.5))
           i = self.create_oval(x - r, y - r, x + r, y + r, fill="#ffffff", outline="", tags=("fx",))
           self.add_particle([i], random.uniform(0.1, 0.5), random.uniform(-0.5, -0.1), 0.0, random.randint(70, 130), 0.5)
       if self.t % 520 == 260 and self.tree_pos:
           x, y = random.choice(self.tree_pos)
           self.leaves(x, y - 26, 2)
       if L > 0.6 and self.t % 700 == 350 and self.flower_pos and len(self.butterflies) < 3:
           x, y = random.choice(self.flower_pos)
           self.butterfly(x, y)
       if self.t % 110 == 40:
           self.ripple()

   def ripple(self, x=None, y=None):
       px, py, pw, ph = self.pond
       if x is None:
           x = px + random.uniform(-pw * 0.6, pw * 0.6)
           y = py + random.uniform(-ph * 0.5, ph * 0.5)
       i = self.create_oval(x, y, x, y, outline="#ffffff", width=2, state="disabled", tags=("fx",))
       self.ripples.append(dict(id=i, x=x, y=y, r=1.0, life=34, max=34))

   def update_ripples(self):
       wave = mix(NIGHT["wave"], DAY["wave"], self.L)
       water = mix(NIGHT["water"], DAY["water"], self.L)
       alive = []
       for rp in self.ripples:
           rp["r"] += 0.6
           rp["life"] -= 1
           if rp["life"] <= 0:
               self.delete(rp["id"])
               continue
           r = rp["r"]
           self.coords(rp["id"], rp["x"] - r, rp["y"] - r * 0.45, rp["x"] + r, rp["y"] + r * 0.45)
           self.itemconfig(rp["id"], outline=mix(wave, water, 1 - rp["life"] / rp["max"]))
           alive.append(rp)
       self.ripples = alive

   def apply_palette(self, L):
       self._pal_L = L
       tint = 1 - abs(2 * L - 1)
       sky = mix(mix(NIGHT["sky"], DAY["sky"], L), "#ff9966", tint * 0.35)
       self.config(bg=sky)
       self.itemconfig("sky", fill=sky)
       for k in PAL_TAGS:
           if k != "sky":
               self.itemconfig(k, fill=mix(NIGHT[k], DAY[k], L))
       self.itemconfig("moonglow", fill=mix(sky, "#fff3b0", 0.18))
       self.itemconfig("sunglow", fill=mix(sky, "#fff3b0", 0.30))
       self.itemconfig("bird", fill=mix("#e8e1c9", "#1b1b2f", L))
       sv = L < 0.55
       if sv != self.stars_vis:
           self.stars_vis = sv
           self.itemconfig("star", state="normal" if sv else "hidden")
       fv = L < 0.5
       if fv != self.flies_vis:
           self.flies_vis = fv
           self.itemconfig("firefly", state="normal" if fv else "hidden")

   def update_orb(self, L):
       """The sun / moon sits still in the sky (just a gentle float); only day <-> night swaps it."""
       moon = L < 0.5
       if moon != self.orb_moon:
           self.orb_moon = moon
           self.itemconfig("moon", state="normal" if moon else "hidden")
           self.itemconfig("sun", state="hidden" if moon else "normal")
       bob = math.sin(self.t * 0.04) * 1.6
       self.move("celestial", 0, bob - self._orb_bob)
       self._orb_bob = bob

   def update_hud(self):
       for key, n in self.counts.items():
           self.itemconfig(f"hud_{key}", text=str(n))
       self.itemconfig("lvl", text=f"Lv.{self.level}")
       x0, y0, x1, y1 = self._bar_coords
       span = max(2, (x1 - x0) - 2)
       sx = x0 + 1 + span * (self.xp / 100.0)
       self.coords(self.xpbar, x0 + 1, y0 + 1, sx, y1 - 1)
       self.coords(self.xpshine, x0 + 1, y0 + 2, max(x0 + 1, sx - 1), y0 + 5)

   def add_xp(self, n):
       self.xp += n
       while self.xp >= 100:
           self.xp -= 100
           self.level += 1
           self.burst(self.jx, self.jy - 40)
           self.jiji_say(f"*puffs chest* Level {self.level}! Not bad for a human.")
       self.update_hud()

   def toast(self, color, text):
       self.toast_id += 1
       tag = f"toast{self.toast_id}"
       if len(self.toasts) >= 2:
           old = self.toasts.pop(0)
           self.delete(old["tag"])
           for tt in self.toasts:
               self.move(tt["tag"], 0, -24)
       y = 84 if self.is_phone() else 62
       y += len(self.toasts) * 24
       rrect(self, 10, y, 114, y + 20, 7, fill="#2f6b3a", outline=OUT, width=3, tags=(tag,))
       self.create_oval(16, y + 4, 26, y + 16, fill=color, outline=OUT, width=2, tags=(tag,))
       outlined(self, 32, y + 10, text, 9, "white", anchor="w", tags=(tag,), thick=1)
       self.toasts.append(dict(tag=tag, life=85))

   def update_toasts(self):
       for tt in list(self.toasts):
           tt["life"] -= 1
           if tt["life"] <= 0:
               idx = self.toasts.index(tt)
               self.delete(tt["tag"])
               self.toasts.remove(tt)
               for later in self.toasts[idx:]:
                   self.move(later["tag"], 0, -24)

   def gain(self, key, label, color):
       self.counts[key] += 1
       self.toast(color, f"+1 {label}")
       self.add_xp(10)
       if callable(self.on_gain):
           self.on_gain(key, label)

   def add_particle(self, ids, vx=0.0, vy=0.0, ay=0.0, life=60, sway=0.0):
       if len(self.particles) > 300:
           for i in ids:
               self.delete(i)
           return
       for i in ids:               # effects never block clicks on whatever is underneath
           self.itemconfig(i, state="disabled")
       self.particles.append(dict(ids=ids, vx=vx, vy=vy, ay=ay, life=life,
                                  sway=sway, ph=random.random() * 6.28))

   def spark(self, x, y, n=1, spread=1.5):
       for _ in range(n):
           i = self.create_text(x, y, text=random.choice("✦✧★"), fill=random.choice(SPARK_COLORS),
                                font=("TkDefaultFont", random.randint(9, 13)), tags=("fx",))
           self.add_particle([i], random.uniform(-spread, spread), random.uniform(-1.8, 0.3),
                             0.07, random.randint(18, 32))

   def heart(self, x, y, n=1):
       for _ in range(n):
           i = self.create_text(x + random.randint(-10, 10), y, text="♥",
                                fill=random.choice(["#ff5d8f", "#ff8fab", "#ff4d6d"]),
                                font=("TkDefaultFont", random.randint(11, 16)), tags=("fx",))
           self.add_particle([i], 0, random.uniform(-1.2, -0.7), 0, 60, 0.6)

   def leaves(self, x, y, n=10):
       for _ in range(n):
           px, py = x + random.randint(-18, 18), y + random.randint(-8, 8)
           i = self.create_oval(px, py, px + 7, py + 4, outline=OUT, tags=("fx",),
                                fill=random.choice(["#95d5b2", "#e9c46a", "#f4a261", "#74c69d"]))
           self.add_particle([i], random.uniform(-0.4, 0.4), random.uniform(0.6, 1.2), 0.0, 90, 0.7)

   def drop(self, x, y):
       i = self.create_line(x, y, x - 1, y + 7, fill="#9ad1ff", width=2, tags=("fx",))
       self.add_particle([i], -0.1, 7.0, 0, 35)

   def bread(self, x, y):
       a = self.create_oval(x - 7, y - 4, x + 7, y + 4, fill="#d08c3c", outline=OUT, width=2, tags=("fx",))
       self.add_particle([a], 0.2, 0.8, 0.12, 50)

   def smoke(self, x, y):
       i = self.create_oval(x - 4, y - 4, x + 4, y + 4, fill="#e3e3ec", outline="", tags=("fx",))
       self.add_particle([i], 0.3, -0.5, 0, 65, 0.2)

   def paw(self, x, y):
       ids = [self.create_oval(x - 4, y - 2, x + 4, y + 4, fill=CREAM, outline=OUT, tags=("fx",))]
       for dx in (-6, -2, 2, 6):
           ids.append(self.create_oval(x + dx - 2, y - 8 + abs(dx) * 0.4,
                                       x + dx + 2, y - 4 + abs(dx) * 0.4,
                                       fill=CREAM, outline=OUT, tags=("fx",)))
       self.add_particle(ids, 0, 0, 0, 65)

   def burst(self, x, y):
       self.spark(x, y, 14, 2.8)

   def update_particles(self):
       alive = []
       for p in self.particles:
           p["ph"] += 0.15
           dx = p["vx"] + math.sin(p["ph"]) * p["sway"]
           for i in p["ids"]:
               self.move(i, dx, p["vy"])
           p["vy"] += p["ay"]
           p["life"] -= 1
           if p["life"] <= 0:
               for i in p["ids"]:
                   self.delete(i)
           else:
               alive.append(p)
       self.particles = alive

   def butterfly(self, x, y):
       col = random.choice(FLOWER_COLORS[:3] + ["#ff9e00"])
       l = self.create_oval(x - 5, y - 3, x - 1, y + 3, fill=col, outline=OUT, state="disabled", tags=("fx",))
       r = self.create_oval(x + 1, y - 3, x + 5, y + 3, fill=col, outline=OUT, state="disabled", tags=("fx",))
       self.butterflies.append(dict(l=l, r=r, x=x, y=y, ph=random.random() * 6,
                                    vx=random.choice([-1, 1]) * random.uniform(0.7, 1.2), life=220))

   def update_butterflies(self):
       alive = []
       for bf in self.butterflies:
           bf["ph"] += 0.25
           bf["x"] += bf["vx"]
           bf["y"] += math.sin(bf["ph"] * 0.5) * 0.6
           wing_w = max(1.5, abs(math.cos(bf["ph"])) * 4.5)
           self.coords(bf["l"], bf["x"] - 1 - wing_w, bf["y"] - 3, bf["x"] - 1, bf["y"] + 3)
           self.coords(bf["r"], bf["x"] + 1, bf["y"] - 3, bf["x"] + 1 + wing_w, bf["y"] + 3)
           bf["life"] -= 1
           if bf["life"] <= 0:
               self.delete(bf["l"])
               self.delete(bf["r"])
           else:
               alive.append(bf)
       self.butterflies = alive

   def flock(self):
       y0 = random.randint(18, max(28, int(self.H * 0.18)))
       col = mix("#e8e1c9", "#1b1b2f", self.L)
       for k in range(4):
           i = self.create_line(0, 0, 1, 1, 2, 2, fill=col, width=3, tags=("bird",))
           self.birds.append(dict(id=i, x=-24 - k * 22, y=y0 + (k % 3) * 7, vx=1.6, vy=0.0, f=k))
       self.tag_bind("bird", "<Button-1>", self.scare)

   def scare(self, _e=None):
       for b in self.birds:
           b["vx"] = 3.8
           b["vy"] = -1.2
       self.jiji_say("*ears flatten* Shoo, noisy birds!")

   def star_click(self, e):
       self.spark(e.x, e.y, 7)
       self.wish()

   def wish(self):
       self.gain("wish", "Wish", "#4cc9f0")
       self.spark(self.orb_xy[0], self.orb_xy[1] + 10, 8)
       self.jiji_say("*twitches whiskers* Wish granted! Don't waste it.")

   def cloud_click(self, idx):
       c = self.clouds[idx]
       for _ in range(14):
           self.drop(c["x"] + random.randint(-22, 22), c["y"] + 8)
       self.jiji_say("Pitter-patter! Care for a shower?")

   def bakery_click(self, _e=None):
       self.gain("bread", "Bread", "#d08c3c")
       self.smoke(*self.chimney)
       self.jiji_say("*sniffs air* Fresh bread from the bakery!")

   def window_click(self, _e=None):
       self.smoke(*self.chimney)
       self.jiji_say("Warm oven glowing inside...")

   def egg_pop(self):
       self.gain("egg", "Egg", "#ff9ecb")
       self.burst(*self.egg_xy)
       self.jiji_say("*tilts head* Spotted egg! Wonder what's inside?")

   def firefly_click(self, _e=None):
       self.gain("fly", "Firefly", "#d9ed3a")
       self.jiji_say("Glow! Little night lanterns.")

   def flower_click(self, petals, x, y):
       self.itemconfig(petals, fill=random.choice(FLOWER_COLORS))
       self.butterfly(x, y)
       self.spark(x, y, 4)

   def paws(self):
       for _ in range(5):
           self.paw(random.randint(40, max(80, self.W - 40)),
                    random.randint(int(self.H * 0.34), max(int(self.H * 0.44), self.H - 22)))
       self.jiji_say("*taps paw* Meow!")

   def rain_all(self):
       self.rain_active = True
       self.rain_timer = 120
       self.jiji_say("*shakes fur* Rain! Quick, find shelter.")

   def bread_rain(self):
       for _ in range(10):
           self.bread(random.randint(40, max(80, self.W - 40)), 20)
       self.gain("bread", "Bread", "#d08c3c")
       self.jiji_say("Bread rain! Best weather ever.")

   def leaf_storm(self):
       for _ in range(22):
           self.leaves(random.randint(30, max(70, self.W - 30)), 30, 1)
       self.jiji_say("Leaves swirling everywhere!")

   def toggle_magic(self):
       self.magic = not self.magic
       self.burst(self.W * 0.5, self.H * 0.45)
       self.jiji_say("*eyes glint* Sparkles!" if self.magic else "Calm meadow again.")

   def trigger_word(self, word):
       w = word.lower()
       if w in self.words:
           self.words[w]()
           return True
       return False

   def tick(self):
       self.t += 1
       # smooth day <-> night fade (only while it is changing)
       d = self.target_L - self.L
       if abs(d) > 0.004:
           self.L += d * 0.07
       elif self.L != self.target_L:
           self.L = self.target_L
       L = self.L
       if L != self._pal_L:
           self.apply_palette(L)
       self.update_orb(L)
       self.update_toasts()
       self.update_particles()
       self.update_butterflies()
       self.update_ripples()
       while not self.oscar_q.empty():
           self.oscar_say(self.oscar_q.get())
           self.add_xp(5)
       for i, c in enumerate(self.clouds):
           c["x"] += c["v"]
           if c["x"] > self.W + 40:
               self.move(f"cloud{i}", -(self.W + 80), 0)
               c["x"] = -40
           else:
               self.move(f"cloud{i}", c["v"], 0)
       self.boat_x += self.boat_dir * 0.30
       pond_center = int(self.W * (0.76 if self.is_phone() else 0.74))
       if abs(self.boat_x - pond_center) > 26:
           self.boat_dir *= -1
       self.move("boat", self.boat_dir * 0.30, 0)
       for i, tr in enumerate(self.trees):
           tr["ph"] += 0.04
           noff = math.sin(tr["ph"]) * 1.2
           self.move(f"canopy{i}", noff - tr["off"], 0)
           tr["off"] = noff
       if self.jump > 0:
           self.jump -= 1
           dy = -2.0 if self.jump > 7 else 2.0
           self.jiji_off += dy
           self.move("jiji", 0, dy)
       elif abs(self.jiji_off) > 0.1:
           self.move("jiji", 0, -self.jiji_off)
           self.jiji_off = 0.0
       if self.lily_hop > 0:
           self.lily_hop -= 1
           dy = -1.5 if self.lily_hop > 5 else 1.5
           self.lily_off += dy
           self.move("lily", 0, dy)
       elif abs(self.lily_off) > 0.1:
           self.move("lily", 0, -self.lily_off)
           self.lily_off = 0.0
       self.update_jiji_idle()
       self.update_lily_idle()
       if L < 0.5:
           for f in self.flies:
               f["vx"] = max(-1.0, min(1.0, f["vx"] + random.uniform(-0.16, 0.16)))
               f["vy"] = max(-0.8, min(0.8, f["vy"] + random.uniform(-0.16, 0.16)))
               f["x"] += f["vx"]
               f["y"] += f["vy"]
               self.move(f["id"], f["vx"], f["vy"])
       if self.t % 420 == 120 and not self.birds:
           self.flock()
       for b in list(self.birds):
           b["x"] += b["vx"]
           b["y"] += b["vy"] + math.sin(self.t * 0.12 + b["f"]) * 0.4
           flap = math.sin(self.t * 0.25 + b["f"]) * 4
           x, y = b["x"], b["y"]
           self.coords(b["id"], x - 6, y - flap, x, y, x + 6, y - flap)
           if b["x"] > self.W + 30 or b["y"] < -20:
               self.delete(b["id"])
               self.birds.remove(b)
       if self.witch_x is not None:
           vx = 1.65
           dy = math.sin(self.t * 0.1) * 0.55
           self.witch_x += vx
           self.witch_y += dy
           self.move("witch", vx, dy)
           self.update_witch()
           if self.t % 7 == 0:
               self.spark(self.witch_x - 50, self.witch_y + 10, 1, 0.6)
           if self.witch_x > self.W + 80:
               self.delete("witch")
               self.witch_x = None
               self.witch_ids = {}
       elif self.t % 300 == 100:
           self.send_witch()
       if self.t % 45 == 0:
           self.smoke(*self.chimney)
       if self.rain_active:
           for _ in range(4):
               self.drop(random.randint(16, max(32, self.W - 16)), int(self.H * 0.20))
           self.rain_timer -= 1
           if self.rain_timer <= 0:
               self.rain_active = False
       if self.magic and self.t % 8 == 0:
           self.spark(random.randint(30, max(60, self.W - 30)),
                      random.randint(int(self.H * 0.28), max(int(self.H * 0.36), self.H - 25)), 2, 1.4)
       self.update_oscar_idle()
       self.ambient(L)
       self.after(25, self.tick)
