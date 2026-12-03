"""characters.py - Jiji, Lily, Oscar (Gemini) and Alice the witch behaviour (mixin for GardenField)."""
import functions as _fn
from functions import *
from functions import _genai_mod, _genai_types


class CharactersMixin:
   def _bubble_at(self, tag, job_attr, cx, cy, text, bg_fill="#fffdf5", fg_fill="#102016", ms=6000):
       self.delete(tag)
       prev = getattr(self, job_attr)
       if prev:
           self.after_cancel(prev)
       wrap_w = min(290, max(130, int(self.W * 0.46)))
       tid = self.create_text(0, 0, text=text, width=wrap_w, anchor="nw", fill=fg_fill,
                              font=("Consolas", 9 if self.is_phone() else 10, "bold"),
                              tags=(tag,))
       bb = self.bbox(tid)
       w, h = bb[2] - bb[0], bb[3] - bb[1]
       x0 = max(8, min(self.W - w - 20, cx - w * 0.5))
       y0 = max(66 if self.is_phone() else 40, cy - h - 18)
       self.coords(tid, x0 + 8, y0 + 4)
       r = rrect(self, x0, y0, x0 + w + 16, y0 + h + 8, 9, fill=bg_fill,
                 outline=OUT, width=3, tags=(tag,))
       tl = self.create_polygon(x0 + w * 0.5 - 4, y0 + h + 6,
                                x0 + w * 0.5 + 8, y0 + h + 6,
                                x0 + w * 0.5, y0 + h + 16,
                                fill=bg_fill, outline=OUT, width=3, tags=(tag,))
       self.tag_lower(tl, tid)
       self.tag_lower(r, tid)
       self.tag_raise(tag)
       setattr(self, job_attr, self.after(ms, lambda: self.delete(tag)))

   def lily_code_bubble(self, raw_code, ms=7000):
       self._bubble_at("lily_bubble", "lily_job",
                        self.lx, self.ly + self.lily_off - 76, raw_code,
                        bg_fill="#f3faff", fg_fill="#0f2942", ms=ms)

   def jiji_say(self, raw_text, ms=5000):
       self.j_end()
       self._bubble_at("jiji_bubble", "jiji_job",
                        self.jx, self.jy + self.jiji_off - 78, raw_text,
                        bg_fill="#fffdf5", fg_fill="#102016", ms=ms)

   def oscar_say(self, text, ms=14000):
       self.spark(self.ox - 19, self.oy - 57, 4, 1.0)
       bubble_y = self.oy - 108 if self.oscar_chat_win else self.oy - 76
       self._bubble_at("oscar_bubble", "oscar_job", self.ox, bubble_y, text,
                        bg_fill="#e8fff8", fg_fill="#0d3b36", ms=ms)

   def _get_genai_client(self, key):
       if _genai_mod is None or _genai_types is None:
           return None
       if self._genai_client is None or self._genai_client_key != key:
           self._genai_client = _genai_mod.Client(
               api_key=key,
               http_options=_genai_types.HttpOptions(timeout=API_TIMEOUT_MS),
           )
           self._genai_client_key = key
       return self._genai_client

   def prompt_api_key(self, reason_prefix=""):
       entered = simpledialog.askstring(
           "Oscar's API Key",
           f"{reason_prefix}Enter your Gemini API key:",
           initialvalue=self.oscar_api_key,
           show="*",
           parent=self.winfo_toplevel(),
       )
       if entered is None:
           return False
       cleaned = entered.strip()
       self.oscar_api_key = cleaned
       if cleaned:
           os.environ["GEMINI_API_KEY"] = cleaned
           self.oscar_say("API key saved. Ask me anything.")
           return True
       self.oscar_say("No API key entered. Tap me anytime to add your key.")
       return False

   def open_oscar_chat(self):
       if self.oscar_chat_win is not None:
           if self.oscar_entry:
               self.oscar_entry.focus_set()
           return
       self.oscar_say("Hello traveler! Ask me anything about Python or the code on screen.", ms=15000)
       box = tk.Frame(self, bg="#0d3b36", padx=4, pady=4, highlightbackground=SKY_ACCENT, highlightthickness=2)
       ent = tk.Entry(box, bg="#e8fff8", fg="#0d3b36", insertbackground="#0d3b36",
                      relief="flat", font=(_fn.UI_FONT, 9, "bold"), width=26)
       ent.pack(side="left", padx=(2, 4), ipady=2)
       ent.insert(0, "")
       ent.bind("<Return>", lambda _e: self._send_oscar_chat())
       ent.bind("<Escape>", lambda _e: self.close_oscar_chat())
       ask_btn = tk.Button(box, text="Ask", bg=GOLD, fg=OUT, relief="flat",
                           font=(_fn.UI_FONT, 8, "bold"), padx=6, cursor="hand2",
                           command=self._send_oscar_chat)
       ask_btn.pack(side="left", padx=(0, 2))
       cls_btn = tk.Button(box, text="✕", bg="#2a9d8f", fg="white", relief="flat",
                           font=(_fn.UI_FONT, 8, "bold"), padx=4, cursor="hand2",
                           command=self.close_oscar_chat)
       cls_btn.pack(side="left")
       cx = max(140, min(self.W - 140, self.ox + 10))
       cy = max(90, self.oy - 82)
       self.oscar_chat_win = self.create_window(cx, cy, window=box, tags=("oscar_chat",))
       self.oscar_entry = ent
       ent.focus_set()

   def close_oscar_chat(self):
       if self.oscar_chat_win is not None:
           self.delete(self.oscar_chat_win)
           self.oscar_chat_win = None
           self.oscar_entry = None

   def _send_oscar_chat(self):
       if not self.oscar_entry:
           return
       question = self.oscar_entry.get().strip()
       if not question:
           return
       self.oscar_entry.delete(0, "end")
       active_code = self.get_code() if callable(self.get_code) else ""
       self.chat_with_oscar(question, active_code)

   def chat_with_oscar(self, question, code_line=""):
       key = (self.oscar_api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
       if not key:
           if not self.prompt_api_key("Enter your Gemini API key first. "):
               return
           key = (self.oscar_api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
           if not key:
               return
       self.oscar_api_key = key
       self.oscar_say("Checking my cart...", ms=20000)
       prompt = self._topic_context() + f"Current code in garden: {code_line}\nUser says to Oscar: {question}"
       fallback = "I couldn't reach my merchant scrolls right now. Check your internet or GEMINI_API_KEY!"
       threading.Thread(target=self._oscar_worker,
                        args=(key, prompt, fallback), daemon=True).start()

   def prompt_question(self, topic_label):
       question = simpledialog.askstring(
           f"Ask Oscar - {topic_label}",
           f"Topic: {topic_label}\nAsk Oscar anything:",
           parent=self.winfo_toplevel(),
       )
       if question is None:
           return
       q_clean = question.strip()
       if not q_clean:
           return
       self.ask_oscar_question(q_clean, topic_label)

   def _oscar_clicked(self, _e=None):
       self.open_oscar_chat()



   def _select_cart_topic(self, item_name, topic_tag):
       self.close_cart_shelf()
       if not self.oscar_api_key:
           if not self.prompt_api_key(f"Topic: {item_name} ({topic_tag}). "):
               return
       self.prompt_question(f"{item_name} - {topic_tag}")


   def ask_oscar_question(self, user_question, topic_context="General"):
       key = (self.oscar_api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
       if not key:
           if not self.prompt_api_key("Enter your API key first. "):
               return
           key = (self.oscar_api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
           if not key:
               return
       self.oscar_api_key = key
       self.oscar_say("Checking my cart...", ms=15000)
       prompt = self._topic_context() + f"Cart topic: {topic_context}\nUser question: {user_question}"
       threading.Thread(target=self._oscar_worker,
                        args=(key, prompt, f"Topic: {topic_context}"), daemon=True).start()

   def ask_oscar(self, token, code_line, local_info):
       key = (self.oscar_api_key or os.environ.get("GEMINI_API_KEY", "")).strip()
       if not key:
           self.oscar_say(local_info)
           return
       self.oscar_api_key = key
       self.oscar_say("Checking my cart...", ms=15000)
       prompt = self._topic_context() + f"Code line: {code_line}\nTapped token: {token}"
       threading.Thread(target=self._oscar_worker,
                        args=(key, prompt, local_info), daemon=True).start()

   def _call_gemini_sdk(self, key, model_name, prompt):
       client = self._get_genai_client(key)
       if client is None:
           raise RuntimeError("google-genai SDK not installed")
       cfg = _genai_types.GenerateContentConfig(
           system_instruction=OSCAR_SYSTEM,
           max_output_tokens=800,
       )
       resp = client.models.generate_content(
           model=model_name,
           contents=prompt,
           config=cfg,
       )
       text = (resp.text or "").strip()
       if not text:
           raise ValueError("Empty response from Gemini SDK")
       return text

   def _call_gemini_rest(self, key, model_name, prompt):
       url = (
           "https://generativelanguage.googleapis.com/v1beta/models/"
           f"{model_name}:generateContent"
       )
       body = {
           "systemInstruction": {"parts": [{"text": OSCAR_SYSTEM}]},
           "contents": [{"parts": [{"text": prompt}]}],
           "generationConfig": {"maxOutputTokens": 800},
       }
       req = urllib.request.Request(
           url,
           data=json.dumps(body).encode("utf-8"),
           headers={
               "Content-Type": "application/json",
               "x-goog-api-key": key,
           },
           method="POST",
       )
       with urllib.request.urlopen(req, timeout=API_TIMEOUT_MS / 1000) as resp:
           raw = resp.read().decode("utf-8")
       data = json.loads(raw)
       candidates = data.get("candidates") or []
       parts = ((candidates[0].get("content") or {}).get("parts") or []) if candidates else []
       text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
       if not text:
           raise ValueError("Empty response from Gemini REST API")
       return text

   def _oscar_worker(self, key, prompt, local_info):
       last_err = None
       for model_name in GEMINI_MODELS:
           for attempt in range(API_RETRIES):
               try:
                   if _genai_mod is not None:
                       text = self._call_gemini_sdk(key, model_name, prompt)
                   else:
                       text = self._call_gemini_rest(key, model_name, prompt)
                   self.oscar_q.put(text)
                   return
               except Exception as exc:
                   last_err = exc
                   err_s = str(exc)
                   low = err_s.lower()
                   if "api key" in low or "api_key_invalid" in low or "401" in err_s or "403" in err_s:
                       self.oscar_q.put(f"{local_info} - check API key")
                       return
                   if "404" in err_s or "not_found" in low:
                       break
                   try:
                       text = self._call_gemini_rest(key, model_name, prompt)
                       self.oscar_q.put(text)
                       return
                   except urllib.error.HTTPError as h_err:
                       last_err = h_err
                       if h_err.code == 404:
                           break
                       if h_err.code in (429, 500, 503):
                           time.sleep(2 * (attempt + 1))
                           continue
                       break
                   except Exception as r_err:
                       last_err = r_err
                       time.sleep(2 * (attempt + 1))
                       continue
       err_note = f" ({type(last_err).__name__}: {str(last_err)[:160]})" if last_err else ""
       self.oscar_q.put(f"{local_info} - offline{err_note}")

   # ---------- Alice (the flying witch) ----------
   def send_witch(self, start_x=None):
       if self.witch_x is not None:
           self.spark(self.witch_x, self.witch_y, 8)
           return
       self.witch_x = -60 if start_x is None else start_x
       # keep the hat and name tag fully on screen, below the HUD
       lo = 92
       hi = max(lo + 4, int(self.H * 0.30))
       self.witch_y = random.randint(lo, hi)
       self.witch_ids = draw_alice(self, self.witch_x, self.witch_y, 1.0, tags=("witch",), t=self.t)
       self.tag_lower("witch", "hud")
       self.tag_bind("witch", "<Button-1>", self._witch_clicked)
       self.tag_bind("witch", "<Enter>", lambda _e: self.config(cursor="hand2"))
       self.tag_bind("witch", "<Leave>", lambda _e: self.config(cursor=""))

   def update_witch(self):
       if self.witch_x is None or not self.witch_ids:
           return
       self.coords(self.witch_ids["cape"], *alice_cape_pts(self.witch_x, self.witch_y, 1.0, self.t))

   def _witch_clicked(self, _e=None):
       self.spark(self.witch_x or 60, self.witch_y, 12)
       if callable(self.on_open_witch):
           self.on_open_witch()

   # ---------- click reactions ----------
   def jiji_click(self, _e=None):
       self.j_end()
       self.jump = 14
       self.heart(self.jx, self.jy - 70, 3)
       self.jiji_say(random.choice(JIJI_LINES))
       self.add_xp(5)

   def lily_hearts(self):
       self.lily_hop = 10
       self.heart(self.lx, self.ly - 68, 4)
       self.lily_code_bubble(random.choice(LILY_LINES))
       self.add_xp(10)

   def jiji_party(self):
       self.j_end()
       self.jump = 16
       self.burst(self.jx, self.jy - 40)
       self.heart(self.jx, self.jy - 70, 5)
       self.jiji_say("*leaps* Meow meow! Party time!")

   def purr(self):
       self.j_end()
       self.heart(self.jx, self.jy - 70, 4)
       self.jiji_say("*curls up* Purrrrr...")

   # ---------- Jiji (black cat, chibi) ----------
   def build_jiji(self, jx, jy):
       K, KO, HI, PINK = "#2b2b3e", "#0f0d16", "#4a4a66", "#ff9aa2"
       self.jx, self.jy = jx, jy
       self.j_state, self.j_t, self.j_next = "idle", 0, random.randint(220, 420)
       self._j_closed = False
       J = ("jiji",)
       self.create_oval(jx - 26, jy - 3, jx + 26, jy + 9, outline="", tags=("shadow",))
       # stack of books beside her (the top one is the one she reads)
       bx = jx + 42
       for i, (col, wd) in enumerate((("#e63946", 32), ("#2a9d8f", 28), ("#ffb703", 24))):
           y1 = jy + 4 - i * 9
           tg = ("jiji_stack_top",) if i == 2 else ()
           self.create_rectangle(bx - wd / 2, y1 - 9, bx + wd / 2, y1, fill=col, outline=OUT, width=3, tags=tg)
           self.create_rectangle(bx + wd / 2 - 7, y1 - 7, bx + wd / 2 - 2, y1 - 2, fill="#fff3d6",
                                 outline="", tags=tg)
           self.create_line(bx - wd / 2 + 4, y1 - 6, bx - wd / 2 + 12, y1 - 6, fill="#ffffff",
                            width=1, tags=tg)
       # tail
       self.tail = self.create_line(0, 0, 1, 1, 2, 2, smooth=True, fill=KO, width=11,
                                    capstyle="round", tags=J)
       self.tail_in = self.create_line(0, 0, 1, 1, 2, 2, smooth=True, fill=K, width=5,
                                       capstyle="round", tags=J)
       # body, collar, paws
       self.create_oval(jx - 16, jy - 30, jx + 16, jy + 4, fill=K, outline=KO, width=3, tags=J)
       self.create_oval(jx - 10, jy - 25, jx - 2, jy - 13, fill=HI, outline="", tags=J)
       for s, side in ((-1, "l"), (1, "r")):
           pt = J + ("jiji_paw_" + side,)
           px0 = jx - 14 if s < 0 else jx + 3
           self.create_oval(px0, jy - 4, px0 + 11, jy + 6, fill=K, outline=KO, width=3, tags=pt)
           for dx in (-3, 3):
               cx0 = jx + s * 8.5 + dx
               self.create_line(cx0, jy + 1, cx0, jy + 5, fill=HI, width=1, tags=pt)
       self.create_line(jx - 13, jy - 25, jx + 13, jy - 25, fill="#e63946", width=5, capstyle="round", tags=J)
       self.create_oval(jx - 4.5, jy - 24, jx + 4.5, jy - 15, fill=GOLD, outline=OUT, width=2, tags=J)
       self.create_line(jx - 3, jy - 19, jx + 3, jy - 19, fill=OUT, width=1, tags=J)
       # ears
       for s, side in ((-1, "l"), (1, "r")):
           tg = J + ("jiji_ear_" + side,)
           self.create_polygon(jx + s * 21, jy - 47, jx + s * 23, jy - 66, jx + s * 19, jy - 74,
                               jx + s * 8, jy - 62, smooth=True, fill=K, outline=KO, width=3, tags=tg)
           self.create_polygon(jx + s * 19, jy - 52, jx + s * 20, jy - 64, jx + s * 18, jy - 68,
                               jx + s * 11, jy - 60, smooth=True, fill=PINK, outline="", tags=tg)
       # reading book (hidden until she reads): cover, pages, text lines, spine, ribbon, flip page, paws
       Bk = J + ("jiji_book",)
       rrect(self, jx - 27, jy + 8, jx + 27, jy + 27, 4, fill="#b5473a", outline=OUT, width=3, state="hidden", tags=Bk)
       self.create_polygon(jx - 24, jy + 10, jx - 1, jy + 6, jx - 1, jy + 22, jx - 24, jy + 24,
                           fill="#fff8e1", outline=OUT, width=2, state="hidden", tags=Bk)
       self.create_polygon(jx + 1, jy + 6, jx + 24, jy + 10, jx + 24, jy + 24, jx + 1, jy + 22,
                           fill="#fff8e1", outline=OUT, width=2, state="hidden", tags=Bk)
       for k in range(3):
           self.create_line(jx - 21, jy + 13 + k * 4.2, jx - 5, jy + 10.5 + k * 4.2, fill="#cdb88f",
                            width=2, state="hidden", tags=Bk)
           self.create_line(jx + 5, jy + 10.5 + k * 4.2, jx + 21, jy + 13 + k * 4.2, fill="#cdb88f",
                            width=2, state="hidden", tags=Bk)
       self.create_line(jx, jy + 6, jx, jy + 22, fill=OUT, width=2, state="hidden", tags=Bk)
       self.create_polygon(jx + 3, jy + 22, jx + 8, jy + 22, jx + 8, jy + 31, jx + 5.5, jy + 28,
                           jx + 3, jy + 31, fill="#ef476f", outline=OUT, width=1, state="hidden", tags=Bk)
       self.j_flip = self.create_polygon(0, 0, 1, 0, 1, 1, 0, 1, fill="#fffdf5", outline=OUT, width=2,
                                         state="hidden", tags=J + ("jiji_flip_page",))
       for s in (-1, 1):
           self.create_oval(jx + s * 15 - 5, jy + 3, jx + s * 15 + 5, jy + 13, fill=K, outline=KO,
                            width=3, state="hidden", tags=Bk)
       # head
       self.create_oval(jx - 23, jy - 62, jx + 23, jy - 22, fill=K, outline=KO, width=3, tags=J)
       self.create_arc(jx - 17, jy - 58, jx - 4, jy - 46, start=95, extent=75, style="arc",
                       outline=HI, width=3, tags=J)
       # eyes (big, glossy) + closed-eye arcs for blinking / licking
       self.j_eyes = []
       for s in (-1, 1):
           ex, ey = jx + s * 9.5, jy - 41
           iris = self.create_oval(ex - 5.5, ey - 6.5, ex + 5.5, ey + 6.5, fill="#ffe27a",
                                   outline=KO, width=1, tags=J + ("jiji_eye",))
           pup = self.create_oval(ex - 2.2, ey - 5, ex + 2.2, ey + 5, fill=KO, outline="",
                                  tags=J + ("jiji_eye",))
           g1 = self.create_oval(ex - 4.2, ey - 5.4, ex - 1.4, ey - 2.6, fill="white", outline="",
                                 tags=J + ("jiji_eye",))
           g2 = self.create_oval(ex + 1.4, ey + 1.6, ex + 3.2, ey + 3.4, fill="white", outline="",
                                 tags=J + ("jiji_eye",))
           self.create_arc(ex - 5.5, ey - 3, ex + 5.5, ey + 4, start=200, extent=140, style="arc",
                           outline="#d8d6f2", width=3, state="hidden", tags=J + ("jiji_lid",))
           self.j_eyes.append((ex, ey, pup, g1, g2))
           self.create_oval(jx + s * 17 - 4.5, jy - 36, jx + s * 17 + 4.5, jy - 30, fill="#d9607f",
                            outline="", tags=J)
           self.create_line(jx + s * 18, jy - 37, jx + s * 28, jy - 40, fill="#e3e1f5", width=1, tags=J)
           self.create_line(jx + s * 18, jy - 34, jx + s * 28, jy - 33, fill="#e3e1f5", width=1, tags=J)
       # nose, mouth, tongue
       self.create_polygon(jx - 2.4, jy - 35, jx + 2.4, jy - 35, jx, jy - 32, fill=PINK, outline="", tags=J)
       self.create_arc(jx - 5, jy - 33, jx, jy - 27, start=200, extent=140, style="arc",
                       outline="#f6b6c4", width=2, tags=J)
       self.create_arc(jx, jy - 33, jx + 5, jy - 27, start=200, extent=140, style="arc",
                       outline="#f6b6c4", width=2, tags=J)
       self.create_oval(jx - 2.6, jy - 30, jx + 2.6, jy - 24, fill="#ff6f91", outline=KO, width=1,
                        state="hidden", tags=J + ("jiji_tongue",))
       # little round reading glasses (hidden until she reads)
       Gl = J + ("jiji_glasses",)
       for s in (-1, 1):
           self.create_oval(jx + s * 9.5 - 8.5, jy - 49.5, jx + s * 9.5 + 8.5, jy - 32.5, fill="",
                            outline="#ffd166", width=2, state="hidden", tags=Gl)
           self.create_line(jx + s * 17.5, jy - 42, jx + s * 23, jy - 45, fill="#ffd166", width=2,
                            state="hidden", tags=Gl)
       self.create_line(jx - 1.5, jy - 41, jx + 1.5, jy - 41, fill="#ffd166", width=2, state="hidden", tags=Gl)
       # paw-licking arm + raised paw (hidden until she grooms)
       Lk = J + ("jiji_lick",)
       self.j_arm_o = self.create_line(0, 0, 1, 1, fill=KO, width=12, capstyle="round", state="hidden", tags=Lk)
       self.j_arm_i = self.create_line(0, 0, 1, 1, fill=K, width=6, capstyle="round", state="hidden", tags=Lk)
       self.j_lpaw = self.create_oval(0, 0, 1, 1, fill=K, outline=KO, width=3, state="hidden", tags=Lk)
       self.j_bean = self.create_oval(0, 0, 1, 1, fill=PINK, outline="", state="hidden", tags=Lk)
       outlined(self, jx, jy + 17, "Jiji", 8, GOLD, anchor="center", tags=J + ("jiji_label",), thick=1)
       self.tag_bind("jiji", "<Button-1>", self.jiji_click)
       self.tag_bind("jiji", "<Double-Button-1>", lambda _e: self.purr())

   def _jiji_eyes(self, dx, dy):
       for ex, ey, pup, g1, g2 in self.j_eyes:
           x, y = ex + dx, ey + dy
           self.coords(pup, x - 2.2, y - 5, x + 2.2, y + 5)
           self.coords(g1, x - 4.2, y - 5.4, x - 1.4, y - 2.6)
           self.coords(g2, x + 1.4, y + 1.6, x + 3.2, y + 3.4)

   def jiji_idle(self, kind):
       """Make Jiji start 'read' or 'lick' right now."""
       self.j_end()
       self.j_begin(kind)

   def j_begin(self, kind):
       self.j_state, self.j_t = kind, 0
       if kind == "read":
           self.itemconfig("jiji_stack_top", state="hidden")
           self.itemconfig("jiji_book", state="normal")
           self.itemconfig("jiji_glasses", state="normal")
           self.itemconfig("jiji_paw_l", state="hidden")
           self.itemconfig("jiji_paw_r", state="hidden")
           self.itemconfig("jiji_label", state="hidden")
           lines = JIJI_READ_LINES
       else:
           self.itemconfig("jiji_paw_r", state="hidden")
           self.itemconfig("jiji_lick", state="normal")
           lines = JIJI_LICK_LINES
       self._bubble_at("jiji_bubble", "jiji_job", self.jx, self.jy + self.jiji_off - 78,
                       random.choice(lines), bg_fill="#fffdf5", fg_fill="#102016", ms=4000)

   def j_end(self):
       if getattr(self, "j_state", "idle") == "idle":
           return
       self.j_state, self.j_t = "idle", 0
       self.j_next = random.randint(380, 700)
       for tag in ("jiji_book", "jiji_flip_page", "jiji_glasses", "jiji_lick", "jiji_tongue"):
           self.itemconfig(tag, state="hidden")
       for tag in ("jiji_stack_top", "jiji_paw_l", "jiji_paw_r", "jiji_label"):
           self.itemconfig(tag, state="normal")
       self._jiji_eyes(0, 0)

   def update_jiji_idle(self):
       t, jx = self.t, self.jx
       jy = self.jy + self.jiji_off
       st = self.j_state
       amp, spd = {"idle": (14, 0.08), "read": (5, 0.05), "lick": (10, 0.11)}[st]
       sw = math.sin(t * spd) * amp
       pts = (jx - 14, jy - 6, jx - 30 + sw * 0.4, jy - 14, jx - 35 + sw, jy - 31)
       self.coords(self.tail, *pts)
       self.coords(self.tail_in, *pts)
       blink = (t + 17) % 190 < 5
       if st == "idle":
           if self.jump == 0:
               self.j_next -= 1
               if self.j_next <= 0:
                   self.j_begin(random.choice(("read", "lick", "read")))
           closed = blink
       elif st == "read":
           self.j_t += 1
           n = self.j_t
           self._jiji_eyes(((n % 44) / 44.0) * 4 - 2, 2.6)      # eyes sweep along the line
           fp = (n % 96) - 70                                    # page flip every ~2.5s
           if 0 <= fp < 14:
               p = fp / 14.0
               fx = jx + 24 * math.cos(math.pi * p)
               lift = math.sin(math.pi * p) * 13
               self.coords(self.j_flip, jx, jy + 6, fx, jy + 10 - lift, fx, jy + 24 - lift, jx, jy + 22)
               self.itemconfig("jiji_flip_page", state="normal")
           else:
               self.itemconfig("jiji_flip_page", state="hidden")
           if n == 170:
               self._bubble_at("jiji_bubble", "jiji_job", jx, jy - 78, random.choice(JIJI_READ_LINES),
                               bg_fill="#fffdf5", fg_fill="#102016", ms=3500)
           closed = blink
           if n >= 330:
               self.j_end()
       else:  # lick
           self.j_t += 1
           n = self.j_t
           mx, my = jx + 9, jy - 31
           if n < 140:                                           # lick the paw
               px = mx + math.sin(n * 0.5) * 1.5
               py = my + math.sin(n * 0.5 + 1.3) * 2.2
               self.itemconfig("jiji_tongue", state="normal" if math.sin(n * 0.5) > 0.15 else "hidden")
           else:                                                 # wipe the ear
               u = (n - 140) / 70.0
               k = 0.5 + 0.5 * math.sin(u * math.pi * 4 - math.pi / 2)
               px, py = mx + (jx + 17 - mx) * k, my + (jy - 54 - my) * k
               self.itemconfig("jiji_tongue", state="hidden")
           self.coords(self.j_arm_o, jx + 11, jy - 14, px, py)
           self.coords(self.j_arm_i, jx + 11, jy - 14, px, py)
           self.coords(self.j_lpaw, px - 6.5, py - 6, px + 6.5, py + 6.5)
           self.coords(self.j_bean, px - 2.6, py - 0.5, px + 2.6, py + 4)
           closed = True
           if n >= 210:
               self.j_end()
       if closed != self._j_closed:
           self._j_closed = closed
           self.itemconfig("jiji_eye", state="hidden" if closed else "normal")
           self.itemconfig("jiji_lid", state="normal" if closed else "hidden")

   # ---------- Lily (white cat, chibi) ----------
   def build_lily(self, lx, ly):
       WH = "#fffaf2"
       self.lx, self.ly = lx, ly
       self._l_blink, self._l_ear = False, 0.0
       L = ("lily",)
       self.create_oval(lx - 24, ly - 3, lx + 24, ly + 9, outline="", tags=("shadow",))
       # yarn ball with a trailing thread (just for decoration)
       yx, yy = lx - 42, ly - 1
       self.create_oval(yx - 9, yy - 9, yx + 9, yy + 9, fill="#ff8fab", outline=OUT, width=3)
       for a0 in (20, 80, 140):
           self.create_arc(yx - 9, yy - 9, yx + 9, yy + 9, start=a0, extent=60, style="arc",
                           outline="#ff5d8f", width=2)
       self.create_line(yx + 9, yy + 4, yx + 16, yy + 10, yx + 26, yy + 4, smooth=True,
                        fill="#ff8fab", width=2, capstyle="round")
       # tail, body, paws, bow
       self.l_tail_o = self.create_line(0, 0, 1, 1, 2, 2, smooth=True, fill=OUT, width=11, capstyle="round", tags=L)
       self.l_tail_i = self.create_line(0, 0, 1, 1, 2, 2, smooth=True, fill=WH, width=5, capstyle="round", tags=L)
       self.create_oval(lx - 15, ly - 28, lx + 15, ly + 4, fill=WH, outline=OUT, width=3, tags=L)
       for s in (-1, 1):
           x0 = lx + s * 3 - (10 if s < 0 else 0)
           self.create_oval(x0, ly - 4, x0 + 10, ly + 6, fill=WH, outline=OUT, width=3, tags=L)
           self.create_line(x0 + 3.5, ly + 1, x0 + 3.5, ly + 5, fill="#e6d5c6", width=1, tags=L)
           self.create_line(x0 + 6.5, ly + 1, x0 + 6.5, ly + 5, fill="#e6d5c6", width=1, tags=L)
       for s in (-1, 1):
           self.create_polygon(lx + s * 1, ly - 24, lx + s * 12, ly - 31, lx + s * 12, ly - 18,
                               fill="#ff6b9a", outline=OUT, width=2, tags=L)
       self.create_oval(lx - 3.5, ly - 27.5, lx + 3.5, ly - 20.5, fill="#ff4d7e", outline=OUT, width=2, tags=L)
       # ears
       for s, side in ((-1, "l"), (1, "r")):
           tg = L + ("lily_ear_" + side,)
           self.create_polygon(lx + s * 20, ly - 50, lx + s * 22, ly - 68, lx + s * 18, ly - 75,
                               lx + s * 7, ly - 64, smooth=True, fill=WH, outline=OUT, width=3, tags=tg)
           self.create_polygon(lx + s * 18, ly - 54, lx + s * 19, ly - 66, lx + s * 17, ly - 70,
                               lx + s * 10, ly - 62, smooth=True, fill="#ffb3c1", outline="", tags=tg)
       # head
       self.create_oval(lx - 22, ly - 64, lx + 22, ly - 24, fill=WH, outline=OUT, width=3, tags=L)
       self.create_arc(lx - 16, ly - 60, lx - 4, ly - 49, start=95, extent=75, style="arc",
                       outline="#ffffff", width=3, tags=L)
       # daisy tucked between the ears
       for k in range(5):
           a = math.radians(90 + 72 * k)
           dx, dy = math.cos(a) * 4.2, -math.sin(a) * 4.2
           self.create_oval(lx + dx - 3, ly - 66 + dy - 3, lx + dx + 3, ly - 66 + dy + 3, fill="white",
                            outline=OUT, width=1, tags=L)
       self.create_oval(lx - 2.4, ly - 68.4, lx + 2.4, ly - 63.6, fill="#f9c74f", outline=OUT, width=1, tags=L)
       # eyes (big blue), blink arcs, blush, nose, mouth, whiskers
       for s in (-1, 1):
           ex, ey = lx + s * 9.5, ly - 43
           self.create_oval(ex - 5.8, ey - 6.5, ex + 5.8, ey + 6.5, fill="#4aa3ff", outline=OUT, width=1,
                            tags=L + ("lily_eye",))
           self.create_oval(ex - 2.4, ey - 5, ex + 2.4, ey + 5, fill=OUT, outline="", tags=L + ("lily_eye",))
           self.create_oval(ex - 4.3, ey - 5.4, ex - 1.5, ey - 2.6, fill="white", outline="", tags=L + ("lily_eye",))
           self.create_oval(ex + 1.4, ey + 1.6, ex + 3.2, ey + 3.4, fill="white", outline="", tags=L + ("lily_eye",))
           self.create_arc(ex - 5.8, ey - 3, ex + 5.8, ey + 4, start=200, extent=140, style="arc",
                           outline=OUT, width=3, state="hidden", tags=L + ("lily_lid",))
           self.create_oval(lx + s * 17 - 4.5, ly - 37, lx + s * 17 + 4.5, ly - 31, fill="#ffb3c7",
                            outline="", tags=L)
           self.create_line(lx + s * 18, ly - 38, lx + s * 28, ly - 41, fill="#b9a89a", width=1, tags=L)
           self.create_line(lx + s * 18, ly - 35, lx + s * 28, ly - 34, fill="#b9a89a", width=1, tags=L)
       self.create_polygon(lx - 2.4, ly - 36, lx + 2.4, ly - 36, lx, ly - 33, fill="#ff8fab", outline=OUT,
                           width=1, tags=L)
       self.create_arc(lx - 5, ly - 34, lx, ly - 28, start=200, extent=140, style="arc", outline=OUT, width=2, tags=L)
       self.create_arc(lx, ly - 34, lx + 5, ly - 28, start=200, extent=140, style="arc", outline=OUT, width=2, tags=L)
       outlined(self, lx, ly + 17, "Lily", 8, "#fff0f3", anchor="center", tags=L, thick=1)
       self.tag_bind("lily", "<Button-1>", lambda _e: self.lily_hearts())

   def update_lily_idle(self):
       t, lx = self.t, self.lx
       ly = self.ly + self.lily_off
       sw = math.sin(t * 0.06) * 8
       pts = (lx + 13, ly - 6, lx + 28 + sw * 0.3, ly - 8, lx + 35 + sw, ly - 24, lx + 28 + sw * 1.5, ly - 36)
       self.coords(self.l_tail_o, *pts)
       self.coords(self.l_tail_i, *pts)
       blink = (t + 90) % 230 < 6
       if blink != self._l_blink:
           self._l_blink = blink
           self.itemconfig("lily_eye", state="hidden" if blink else "normal")
           self.itemconfig("lily_lid", state="normal" if blink else "hidden")
       off = -2.5 if (t % 410) < 10 and (t % 4) < 2 else 0.0    # little ear twitch
       if off != self._l_ear:
           self.move("lily_ear_r", 0, off - self._l_ear)
           self._l_ear = off

   # ---------- cat drawing (shared chibi head) ----------
   def _draw_cat_head(self, cx, cy, s, tags, fur="#f4a259", inner="#ff8fab", eye="#95d5b2",
                      shade="#d9822b", stripes="#c9712a", eye_tag=None):
       draw_cat_head(self, cx, cy, s, tags, fur, inner, eye, shade, stripes, eye_tag)

   # ---------- lesson awareness ----------
   def _lesson_info(self):
       fn = getattr(self, "get_topic", None)
       if callable(fn):
           try:
               return fn() or {}
           except Exception:
               return {}
       return {}

   def _topic_context(self):
       info = self._lesson_info()
       if not info:
           code = self.get_code() if callable(self.get_code) else ""
           return f"The learner's current code is: {code}\n" if code else ""
       bits = [f"The learner is studying {info.get('category', '?')} > {info.get('subcategory', '?')}"]
       if info.get("title"):
           bits.append(f"lesson '{info['title']}' ({info.get('tier', '')})")
       text = " - ".join(bits) + "."
       if info.get("code"):
           text += f" Code on screen: {info['code']}"
       if info.get("explanation"):
           text += f" Lesson note: {info['explanation']}"
       return text + "\n"

   # ---------- zoomed-in cart shop ----------
   def close_cart_shelf(self):
       job = getattr(self, "_shop_job", None)
       if job is not None:
           try:
               self.after_cancel(job)
           except Exception:
               pass
           self._shop_job = None
       fx = getattr(self, "_shop_fx_job", None)
       if fx is not None:
           try:
               self.after_cancel(fx)
           except Exception:
               pass
           self._shop_fx_job = None
       self.delete("shop")
       self.delete("cart_shelf")
       try:
           self.config(cursor="")
       except Exception:
           pass
       self.cart_open = False
       self.cart_items_drawn = False

   close_cart_shop = close_cart_shelf

   def _cart_clicked(self, _e=None):
       if self.cart_open:
           self.close_cart_shelf()
           return
       self.cart_open = True
       self._shop_step(0)

   def _shop_target(self):
       mx = max(12, int(self.W * 0.05))
       my = max(8, int(self.H * 0.05))
       return (mx, my, self.W - mx, self.H - my)

   def _shop_step(self, n):
       if not self.cart_open:
           return
       steps = 12
       t = n / steps
       e = 1 - (1 - t) ** 3
       sx0, sy0, sx1, sy1 = self.ox + 6, self.oy - 54, self.ox + 64, self.oy + 6
       tx0, ty0, tx1, ty1 = self._shop_target()
       box = tuple(a + (b - a) * e for a, b in ((sx0, tx0), (sy0, ty0), (sx1, tx1), (sy1, ty1)))
       self.delete("shop")
       self.create_rectangle(0, 0, self.W, self.H, fill="#050a07", stipple="gray50",
                             outline="", tags=("shop", "shop_bg"))
       self.tag_bind("shop_bg", "<Button-1>", lambda _e: self.close_cart_shelf())
       rrect(self, box[0] - 3, box[1] - 3, box[2] + 3, box[3] + 3, 18, fill=OUT, outline="", tags=("shop",))
       rrect(self, *box, 16, fill=WOOD, outline=GOLD, width=3, tags=("shop",))
       if n < steps:
           self.tag_raise("shop")
           self._shop_job = self.after(18, lambda: self._shop_step(n + 1))
       else:
           self._shop_job = None
           self._draw_shop_contents(*box)
           self.tag_raise("shop")

   def _shop_icon(self, name, cx, cy, r, T):
       o = OUT
       if name == "THIS LESSON":
           self.create_polygon(cx - r, cy - r * 0.5, cx, cy - r * 0.2, cx, cy + r * 0.8, cx - r, cy + r * 0.5,
                               fill="#4cc9f0", outline=o, width=2, tags=T)
           self.create_polygon(cx + r, cy - r * 0.5, cx, cy - r * 0.2, cx, cy + r * 0.8, cx + r, cy + r * 0.5,
                               fill="#a2e4ff", outline=o, width=2, tags=T)
           for k in (0.0, 0.28):
               self.create_line(cx - r * 0.8, cy - r * 0.15 + r * k, cx - r * 0.15, cy + r * 0.05 + r * k, fill="white", width=2, tags=T)
               self.create_line(cx + r * 0.8, cy - r * 0.15 + r * k, cx + r * 0.15, cy + r * 0.05 + r * k, fill="#3a86a8", width=2, tags=T)
       elif name == "Syntax Scroll":
           self.create_rectangle(cx - r * 0.75, cy - r * 0.7, cx + r * 0.75, cy + r * 0.7, fill="#fff3c4", outline=o, width=2, tags=T)
           for yy in (-0.7, 0.7):
               self.create_oval(cx - r * 0.95, cy + yy * r - r * 0.2, cx + r * 0.95, cy + yy * r + r * 0.2,
                                fill="#e9c46a", outline=o, width=2, tags=T)
           for k in (-0.3, 0.0, 0.3):
               self.create_line(cx - r * 0.5, cy + k * r, cx + r * 0.5, cy + k * r, fill="#8a5a2b", width=2, tags=T)
       elif name == "Variable Flask":
           self.create_polygon(cx - r * 0.25, cy - r * 0.9, cx + r * 0.25, cy - r * 0.9, cx + r * 0.25, cy - r * 0.3,
                               cx + r * 0.8, cy + r * 0.7, cx - r * 0.8, cy + r * 0.7, cx - r * 0.25, cy - r * 0.3,
                               fill="#d8f3ff", outline=o, width=2, tags=T)
           self.create_polygon(cx - r * 0.55, cy + r * 0.05, cx + r * 0.55, cy + r * 0.05, cx + r * 0.8, cy + r * 0.7,
                               cx - r * 0.8, cy + r * 0.7, fill="#80ed99", outline="", tags=T)
           self.create_rectangle(cx - r * 0.3, cy - r * 1.05, cx + r * 0.3, cy - r * 0.85, fill="#a0522d", outline=o, width=2, tags=T)
           self.create_oval(cx - r * 0.2, cy + r * 0.25, cx - r * 0.02, cy + r * 0.43, fill="white", outline="", tags=T)
       elif name == "String Prism":
           self.create_polygon(cx, cy - r * 0.9, cx + r * 0.85, cy + r * 0.7, cx - r * 0.85, cy + r * 0.7,
                               fill="#a2d2ff", outline=o, width=2, tags=T)
           for k, col in enumerate(("#ef476f", "#ffd166", "#80ed99", "#4cc9f0", "#c77dff")):
               self.create_line(cx + r * 0.3, cy + r * (0.05 + k * 0.12), cx + r * 1.05, cy + r * (-0.05 + k * 0.2),
                                fill=col, width=2, tags=T)
       elif name == "Logic Compass":
           self.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#fff3c4", outline=o, width=3, tags=T)
           self.create_oval(cx - r * 0.82, cy - r * 0.82, cx + r * 0.82, cy + r * 0.82, fill="", outline="#c9a227", width=2, tags=T)
           self.create_polygon(cx, cy - r * 0.7, cx + r * 0.2, cy, cx - r * 0.2, cy, fill="#ef476f", outline=o, width=1, tags=T)
           self.create_polygon(cx, cy + r * 0.7, cx + r * 0.2, cy, cx - r * 0.2, cy, fill="#4cc9f0", outline=o, width=1, tags=T)
           self.create_oval(cx - r * 0.1, cy - r * 0.1, cx + r * 0.1, cy + r * 0.1, fill=GOLD, outline=o, width=1, tags=T)
       else:  # List Satchel
           self.create_polygon(cx - r * 0.9, cy - r * 0.1, cx - r * 0.55, cy - r * 0.75, cx + r * 0.55, cy - r * 0.75,
                               cx + r * 0.9, cy - r * 0.1, cx + r * 0.9, cy + r * 0.8, cx - r * 0.9, cy + r * 0.8,
                               fill="#b5651d", outline=o, width=2, smooth=True, tags=T)
           self.create_polygon(cx - r * 0.9, cy - r * 0.1, cx - r * 0.55, cy - r * 0.75, cx + r * 0.55, cy - r * 0.75,
                               cx + r * 0.9, cy - r * 0.1, cx, cy + r * 0.3, fill="#d08c3c", outline=o, width=2, tags=T)
           self.create_oval(cx - r * 0.15, cy + r * 0.15, cx + r * 0.15, cy + r * 0.45, fill=GOLD, outline=o, width=2, tags=T)

   def _draw_shop_contents(self, x0, y0, x1, y1):
       T = ("shop",)
       pw, ph = x1 - x0, y1 - y0
       info = self._lesson_info()
       lesson_title = info.get("title") or "Your current lesson"
       # wood planks + gold inlay + rivets
       for yy in range(int(y0 + 40), int(y1 - 6), 26):
           self.create_line(x0 + 6, yy, x1 - 6, yy, fill="#74482d", width=1, tags=T)
       rrect(self, x0 + 6, y0 + 36, x1 - 6, y1 - 6, 12, fill="", outline=GOLD, width=2, tags=T)
       for rx, ry in ((x0 + 14, y0 + 44), (x1 - 14, y0 + 44), (x0 + 14, y1 - 14), (x1 - 14, y1 - 14)):
           self.create_oval(rx - 4, ry - 4, rx + 4, ry + 4, fill="#e8c35b", outline=OUT, width=2, tags=T)
           self.create_oval(rx - 2, ry - 2, rx, ry, fill="white", outline="", tags=T)
       # striped awning with shadow underneath
       n = max(6, int(pw // 48))
       sw = pw / n
       self.create_rectangle(x0 + 4, y0 + 30, x1 - 4, y0 + 44, fill="#2d1a0c", outline="", stipple="gray50", tags=T)
       for i in range(n):
           col = "#e63946" if i % 2 == 0 else "#fff8e1"
           self.create_rectangle(x0 + i * sw, y0 + 2, x0 + (i + 1) * sw, y0 + 12, fill=col, outline="", tags=T)
           self.create_arc(x0 + i * sw, y0 - 12, x0 + (i + 1) * sw, y0 + 36, start=180, extent=180,
                           style="chord", fill=col, outline=OUT, width=2, tags=T)
       self.create_line(x0 + 4, y0 + 2, x1 - 4, y0 + 2, fill=OUT, width=3, tags=T)
       # title ribbon
       mx = (x0 + x1) / 2
       self.create_polygon(mx - 130, y0 + 50, mx - 112, y0 + 50, mx - 112, y0 + 82, mx - 130, y0 + 82, mx - 120, y0 + 66,
                           fill="#8b1e2d", outline=OUT, width=2, tags=T)
       self.create_polygon(mx + 130, y0 + 50, mx + 112, y0 + 50, mx + 112, y0 + 82, mx + 130, y0 + 82, mx + 120, y0 + 66,
                           fill="#8b1e2d", outline=OUT, width=2, tags=T)
       rrect(self, mx - 120, y0 + 46, mx + 120, y0 + 78, 8, fill="#c1272d", outline=OUT, width=3, tags=T)
       rrect(self, mx - 114, y0 + 50, mx + 114, y0 + 58, 4, fill="#e5535a", outline="", tags=T)
       outlined(self, mx, y0 + 63, "OSCAR'S CART", 13, GOLD, anchor="center", tags=T, thick=2)
       sub = f"{info.get('category', 'Python')}  >  {info.get('subcategory', '')}  >  {lesson_title}"
       self.create_text(mx, y0 + 92, text=sub, fill=MINT, font=(_fn.UI_FONT, 8, "bold"), tags=T)
       # status chips (level + coins) top-right
       chips = [(f"Lv.{self.level}", "#ffd166")] + [(str(v), c) for (k, c), v in zip(
           (("bread", "#d08c3c"), ("wish", "#4cc9f0"), ("fly", "#d9ed3a"), ("egg", "#ff9ecb")),
           [self.counts.get(k2, 0) for k2 in ("bread", "wish", "fly", "egg")])]
       cx_ = x1 - 20
       for label, col in reversed(chips):
           cw_ = 20 + 8 * len(label)
           rrect(self, cx_ - cw_, y0 + 52, cx_, y0 + 74, 8, fill="#1d1208", outline=GOLD, width=2, tags=T)
           self.create_oval(cx_ - cw_ + 4, y0 + 57, cx_ - cw_ + 15, y0 + 68, fill=col, outline=OUT, width=1, tags=T)
           self.create_text(cx_ - 6, y0 + 63, text=label, anchor="e", fill="white", font=(_fn.UI_FONT, 8, "bold"), tags=T)
           cx_ -= cw_ + 6

       top = y0 + 104
       bottom = y1 - 56
       # Oscar portrait on a spotlight
       lx0 = x0 + 18
       lw = int(pw * 0.27)
       lx1 = lx0 + lw
       rrect(self, lx0, top, lx1, bottom, 14, fill="#18301f", outline=OUT, width=4, tags=T)
       rrect(self, lx0 + 4, top + 4, lx1 - 4, bottom - 4, 11, fill="#22402b", outline=GOLD, width=1, tags=T)
       area = max(60, bottom - top)
       s = max(0.8, min(lw / 50.0, area / 120.0, 2.6))
       cx = (lx0 + lx1) / 2
       cy = top + area * 0.40
       self.create_oval(cx - 34 * s, cy - 30 * s, cx + 34 * s, cy + 48 * s, fill="#fff3b0", outline="", stipple="gray12", tags=T)
       self.create_oval(cx - 26 * s, cy - 20 * s, cx + 26 * s, cy + 46 * s, fill="#fff3b0", outline="", stipple="gray25", tags=T)
       self.create_line(cx + 14 * s, cy + 22 * s, cx + 38 * s, cy + 18 * s, cx + 40 * s, cy + 2 * s, cx + 30 * s, cy - 8 * s,
                        smooth=True, fill=OUT, width=max(5, 8 * s), capstyle="round", tags=T)
       self.create_line(cx + 14 * s, cy + 22 * s, cx + 38 * s, cy + 18 * s, cx + 40 * s, cy + 2 * s, cx + 30 * s, cy - 8 * s,
                        smooth=True, fill="#f4a259", width=max(3, 5 * s), capstyle="round", tags=T)
       self.create_oval(cx - 20 * s, cy + 6 * s, cx + 20 * s, cy + 46 * s, fill="#2a9d8f", outline=OUT, width=3, tags=T)
       self.create_oval(cx - 12 * s, cy + 12 * s, cx + 4 * s, cy + 32 * s, fill="#3fc1b0", outline="", tags=T)
       self.create_rectangle(cx - 7 * s, cy + 26 * s, cx + 7 * s, cy + 42 * s, fill="#6f4518", outline=OUT, width=1, tags=T)
       self.create_oval(cx - 15 * s, cy + 8 * s, cx + 15 * s, cy + 18 * s, fill="#e63946", outline=OUT, width=2, tags=T)
       self.create_oval(cx - 3 * s, cy + 16 * s, cx + 3 * s, cy + 22 * s, fill=GOLD, outline=OUT, width=1, tags=T)
       self._draw_cat_head(cx, cy, s * 1.5 if area > 190 else s * 1.2, T)
       rrect(self, lx0 + 10, bottom - 32, lx1 - 10, bottom - 10, 7, fill="#5e3b22", outline=GOLD, width=2, tags=T)
       self.create_text((lx0 + lx1) / 2, bottom - 21, text="Oscar - Merchant Cat", fill=CREAM,
                        font=(_fn.UI_FONT, 7, "bold"), tags=T)

       # shelves of goods
       rx0 = lx1 + 20
       rx1 = x1 - 18
       goods = [("THIS LESSON", lesson_title, "lesson")] + [(a, b, c) for a, b, c in CART_TOPICS]
       cols, rows, gap = 3, 2, 14
       cw = (rx1 - rx0 - gap * (cols - 1)) / cols
       row_h = (bottom - top - gap) / rows
       rarity = ["#ffd166", "#4cc9f0", "#80ed99", "#ffb347", "#c77dff", "#ff8fab"]
       self._shop_cards = []
       for idx, (name, tag, _tip) in enumerate(goods[:cols * rows]):
           col, row = idx % cols, idx // cols
           cx0 = rx0 + col * (cw + gap)
           ry = top + row * (row_h + gap)
           cy0, cy1 = ry, ry + row_h - 14
           cx1 = cx0 + cw
           rc = rarity[idx % len(rarity)]
           self.create_rectangle(cx0 - 8, cy1 - 2, cx1 + 8, ry + row_h, fill="#5e3b22", outline=OUT, width=3, tags=T)
           self.create_rectangle(cx0 - 8, cy1 - 2, cx1 + 8, cy1 + 3, fill="#8a5a3c", outline="", tags=T)
           itag = f"shop_item_{idx}"
           glow = rrect(self, cx0 - 3, cy0 - 3, cx1 + 3, cy1 + 3, 12, fill=rc, outline=OUT, width=2, tags=T + (itag,))
           card = rrect(self, cx0, cy0, cx1, cy1, 10, fill="#f3d9a4", outline=ROW_EDGE, width=2, tags=T + (itag,))
           ch = cy1 - cy0
           rrect(self, cx0 + 3, cy0 + 3, cx1 - 3, cy0 + ch * 0.46, 8, fill=rc, outline="", stipple="gray50", tags=T + (itag,))
           r = max(10, min(cw, ch) * 0.17)
           icx, icy = (cx0 + cx1) / 2, cy0 + ch * 0.25
           self.create_oval(icx - r * 1.25, icy - r * 1.25, icx + r * 1.25, icy + r * 1.25, fill="#fff8e1", outline=OUT, width=2, tags=T + (itag,))
           self._shop_icon(name, icx, icy, r, T + (itag,))
           self.create_text(icx, cy0 + ch * 0.62, text=name, fill="#3b2410", font=(_fn.UI_FONT, 9, "bold"),
                            width=cw - 14, tags=T + (itag,))
           self.create_text(icx, cy0 + ch * 0.76, text=tag, fill="#7a5a35", font=(_fn.UI_FONT, 7, "bold"),
                            width=cw - 14, tags=T + (itag,))
           pill_w = min(cw * 0.5, 84)
           rrect(self, icx - pill_w / 2, cy1 - 25, icx + pill_w / 2, cy1 - 7, 8, fill=GOLD, outline=OUT, width=2, tags=T + (itag,))
           rrect(self, icx - pill_w / 2 + 3, cy1 - 23, icx + pill_w / 2 - 3, cy1 - 17, 4, fill="#fff0a8", outline="", tags=T + (itag,))
           self.create_text(icx, cy1 - 16, text="ASK", fill=OUT, font=(_fn.UI_FONT, 8, "bold"), tags=T + (itag,))
           self._shop_cards.append((cx0, cy0, cx1, cy1))
           self.tag_bind(itag, "<Enter>", lambda _e, g=glow, c=card: (self.itemconfig(g, fill="#ffffff", outline=ACCENT), self.itemconfig(c, outline=ACCENT), self.config(cursor="hand2")))
           self.tag_bind(itag, "<Leave>", lambda _e, g=glow, c=card, k=rc: (self.itemconfig(g, fill=k, outline=OUT), self.itemconfig(c, outline=ROW_EDGE), self.config(cursor="")))
           self.tag_bind(itag, "<Button-1>", lambda _e, nm=name, tg=tag: self._shop_pick(nm, tg))

       # bottom bar: Oscar's line + buttons
       by0, by1 = y1 - 46, y1 - 14
       rrect(self, x0 + 14, by0, x1 - 300, by1, 10, fill="#2b1a0c", outline=GOLD, width=2, tags=T)
       msg = f"Welcome, traveler! I see you're on '{lesson_title}'. Pick something off my shelf and ask me about it."
       self.create_text(x0 + 26, (by0 + by1) / 2, text=msg, anchor="w", fill=CREAM,
                        font=(_fn.UI_FONT, 8, "bold"), width=max(120, pw - 340), tags=T)
       bx = x1 - 16
       rrect(self, bx - 72, by0, bx, by1, 9, fill="#ba2d4a", outline=OUT, width=3, tags=T + ("shop_close",))
       rrect(self, bx - 68, by0 + 3, bx - 4, by0 + 11, 5, fill="#ef476f", outline="", tags=T + ("shop_close",))
       self.create_text(bx - 36, (by0 + by1) / 2 + 1, text="Close", fill="white", font=(_fn.UI_FONT, 9, "bold"), tags=T + ("shop_close",))
       rrect(self, bx - 196, by0, bx - 82, by1, 9, fill="#e0a800", outline=OUT, width=3, tags=T + ("shop_chat",))
       rrect(self, bx - 192, by0 + 3, bx - 86, by0 + 11, 5, fill="#ffe08a", outline="", tags=T + ("shop_chat",))
       self.create_text(bx - 139, (by0 + by1) / 2 + 1, text="Ask anything", fill=OUT, font=(_fn.UI_FONT, 9, "bold"), tags=T + ("shop_chat",))
       self.tag_bind("shop_close", "<Button-1>", lambda _e: self.close_cart_shelf())
       self.tag_bind("shop_chat", "<Button-1>", lambda _e: (self.close_cart_shelf(), self.open_oscar_chat()))
       self._shop_sparkle()

   def _shop_sparkle(self):
       if not self.cart_open:
           return
       cards = getattr(self, "_shop_cards", [])
       if cards:
           a, b, c, d = random.choice(cards)
           px, py = random.uniform(a + 6, c - 6), random.uniform(b + 6, d - 6)
           i = self.create_text(px, py, text=random.choice("✦✧"), fill="white",
                                font=("TkDefaultFont", random.randint(9, 14)), tags=("shop", "shop_fx"))
           self.tag_raise("shop")
           self.after(380, lambda i=i: self.delete(i))
       self._shop_fx_job = self.after(260, self._shop_sparkle)

   def _shop_pick(self, name, tag):
       if name == "THIS LESSON":
           info = self._lesson_info()
           label = info.get("title") or "Current lesson"
           self._select_cart_topic(label, "this lesson")
       else:
           self._select_cart_topic(name, tag)

   def update_oscar_idle(self):
       if not getattr(self, "oscar_tail_ids", None):
           return
       t = self.t
       ox, oy = self.ox, self.oy
       sw = math.sin(t * 0.07) * 5
       pts = [ox - 14, oy - 4, ox - 30, oy - 4 + sw * 0.3, ox - 36 - sw * 0.4, oy - 16, ox - 28 - sw, oy - 28 + sw * 0.6]
       for i in self.oscar_tail_ids:
           self.coords(i, *pts)
       off = math.sin(t * 0.09) * 0.8
       self.move("oscar_head", 0, off - self._osc_off)
       self._osc_off = off
       blink = (t % 170) < 5
       if blink != self._osc_blink:
           self._osc_blink = blink
           self.itemconfig("oscar_eye", state="hidden" if blink else "normal")
           self.itemconfig("oscar_eye_lid", state="normal" if blink else "hidden")
