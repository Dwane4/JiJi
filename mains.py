"""main.py - run this file to start the app."""
from functions import *
from places import GardenField

# ----------------------------------------------------------------- APP -----
def main():
   root = tk.Tk()
   root.title("Jiji's Code Garden")
   root.minsize(400, 560)
   pick_font(root)
   root.configure(bg=BG)
   root.grid_propagate(False)
   root.grid_rowconfigure(0, weight=1, minsize=120)
   root.grid_rowconfigure(1, weight=0)
   root.grid_columnconfigure(0, weight=1)
   root.geometry("1280x780")
   try:
       root.state("zoomed")
   except Exception:
       pass
   root.update()
   w = max(400, root.winfo_width())
   h = max(560, root.winfo_height())

   brew_win = {"ref": None}
   last = {"size": None}

   def open_witch_brew(code_str=None):
       existing = brew_win["ref"]
       if existing is not None and existing.winfo_exists():
           existing.lift()
           if code_str:
               existing._set_potion_code(code_str, auto_brew=False)
           return
       win = WitchBrewWindow(
           root,
           initial_code=code_str or reviewer.active_code,
           on_reward=lambda: field.add_xp(10),
       )
       brew_win["ref"] = win

   field = GardenField(
       root,
       width=w,
       height=max(160, h - 190),
       on_open_witch=lambda: open_witch_brew(reviewer.active_code),
       get_code=lambda: reviewer.active_code,
       get_topic=lambda: reviewer.topic_info(),
   )
   field.grid(row=0, column=0, sticky="nsew")

   def apply_layout(total_w=None, total_h=None):
       cw = total_w if total_w else max(400, root.winfo_width())
       ch = total_h if total_h else max(560, root.winfo_height())
       rev_h = reviewer.fit(cw, ch)
       root.grid_rowconfigure(1, minsize=rev_h)
       field.rebuild(cw, max(120, ch - rev_h))

   reviewer = CodeReviewerPanel(
       root,
       field,
       on_toggle_size=apply_layout,
       on_open_witch=open_witch_brew,
   )
   reviewer.grid(row=1, column=0, sticky="nsew")

   def on_resize(event):
       if event.widget is not root:
           return
       key = (event.width, event.height)
       if key == last["size"]:
           return
       last["size"] = key
       apply_layout(event.width, event.height)

   root.bind("<Key>", reviewer.handle_key)
   root.bind("<Configure>", on_resize)
   apply_layout(w, h)
   root.mainloop()

if __name__ == "__main__":
   main()
