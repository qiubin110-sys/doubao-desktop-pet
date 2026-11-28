from PIL import Image
import os
src = os.path.join("assets", "idle.png")
img = Image.open(src).convert("RGBA")
w, h = img.size
side = max(w, h)
canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
canvas.paste(img, ((side - w) // 2, (side - h) // 2), img)
canvas.resize((256, 256), Image.LANCZOS).save(os.path.join("packaging", "icon.ico"),
    sizes=[(16,16),(24,24),(32,32),(48,48),(64,64),(128,128),(256,256)])
print("icon ok", side)
