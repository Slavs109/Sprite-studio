import json
import urllib.request
from pathlib import Path
from PIL import Image, ImageTk
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

def split_sheet(image, cols, rows):
    if cols < 1 or rows < 1 or image.width % cols or image.height % rows:
        raise ValueError("Grid must divide image dimensions exactly")
    w,h=image.width//cols,image.height//rows
    return [image.crop((x*w,y*h,(x+1)*w,(y+1)*h)).convert("RGBA") for y in range(rows) for x in range(cols)]

def export_frames(frames, folder, fps):
    if not frames or not 1 <= fps <= 60:
        raise ValueError("Frames required; FPS must be 1–60")
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    names=[]
    for i,frame in enumerate(frames):
        name=f"frame_{i:04}.png"
        frame.save(folder/name)
        names.append(name)
    (folder/"animation.json").write_text(json.dumps({"fps":fps,"frames":names},indent=2),encoding="utf-8")

def submit_workflow(path):
    workflow=json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(workflow,dict) or not workflow or not all(isinstance(v,dict) and "class_type" in v for v in workflow.values()):
        raise ValueError("Export an API-format ComfyUI workflow")
    request=urllib.request.Request("http://127.0.0.1:8188/prompt",data=json.dumps({"prompt":workflow}).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(request,timeout=5) as response:
        return json.load(response)["prompt_id"]

class Studio:
    def __init__(self,root):
        self.root=root
        self.image=None
        self.frames=[]
        self.index=0
        root.title("Sprite Studio")
        root.geometry("780x620")
        panel=ttk.Frame(root,padding=16)
        panel.pack(fill="both",expand=True)
        ttk.Label(panel,text="SPRITE STUDIO",font=("TkDefaultFont",22,"bold")).pack(anchor="w")
        controls=ttk.Frame(panel)
        controls.pack(fill="x",pady=12)
        self.cols=tk.IntVar(value=4)
        self.rows=tk.IntVar(value=2)
        self.fps=tk.IntVar(value=8)
        for label,var in [("Columns",self.cols),("Rows",self.rows),("FPS",self.fps)]:
            ttk.Label(controls,text=label).pack(side="left")
            ttk.Spinbox(controls,from_=1,to=60,textvariable=var,width=4).pack(side="left",padx=5)
        for label,fn in [("Import",self.load),("Split",self.split),("Export",self.export),("Queue AI workflow",self.queue)]:
            ttk.Button(panel,text=label,command=lambda f=fn:self.guard(f)).pack(fill="x",pady=3)
        self.preview=tk.Label(panel,bg="#202532")
        self.preview.pack(fill="both",expand=True,pady=12)
        self.status=tk.StringVar(value="Import a sprite sheet to begin")
        ttk.Label(panel,textvariable=self.status).pack(anchor="w")
        self.tick()
    def guard(self,fn):
        try: fn()
        except Exception as e: messagebox.showerror("Sprite Studio",str(e))
    def load(self):
        path=filedialog.askopenfilename(filetypes=[("Images","*.png *.webp *.jpg")])
        if path:
            with Image.open(path) as image: self.image=image.convert("RGBA")
            self.frames=[]
            self.status.set(f"Loaded {self.image.size}")
            self.show(self.image)
    def split(self):
        if self.image is None: raise ValueError("Import an image first")
        self.frames=split_sheet(self.image,self.cols.get(),self.rows.get())
        self.index=0
        self.status.set(f"{len(self.frames)} frames")
    def show(self,image):
        image=image.copy()
        image.thumbnail((440,320),Image.Resampling.NEAREST)
        self.photo=ImageTk.PhotoImage(image)
        self.preview.configure(image=self.photo)
    def tick(self):
        try:
            fps=max(1,min(60,self.fps.get()))
        except tk.TclError: fps=8
        if self.frames:
            self.show(self.frames[self.index%len(self.frames)])
            self.index+=1
        self.root.after(1000//fps,self.tick)
    def export(self):
        folder=filedialog.askdirectory()
        if folder: export_frames(self.frames,folder,self.fps.get())
    def queue(self):
        path=filedialog.askopenfilename(filetypes=[("API workflow","*.json")])
        if path: self.status.set("Queued: "+submit_workflow(path))

if __name__=="__main__":
    root=tk.Tk()
    Studio(root)
    root.mainloop()
