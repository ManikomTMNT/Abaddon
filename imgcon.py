from PIL import Image

f = ""

img = Image.open("iro.png").convert("RGB")
name = "sprite"

w, h, = img.size

pix = img.load()
final_img = []

pallete = [(0, 31, 0)] # the only thing that can truly be transparent

for y in range(h):
    for x in range(w):
        r, g, b = pix[x, y]

        color = (r >> 3, g >> 3, b >> 3)

        if color not in pallete:
            pallete.append(color)

        # store ind
        final_img.append(pallete.index(color))


# width height pallete len 0
f += f"\n{name}_data:\n.WORD {hex(w).upper()}, {hex(h).upper()}\n.WORD {hex(len(pallete)).upper()}, {hex(0)}"

f += f"\n{name}_data_pallete:"
for c in pallete:
    f += f"\n.WORD {hex(c[0]).upper()}, {hex(c[1]).upper()}\n.WORD {hex(c[2]).upper()}, {hex(0)}"

f += f"\n.WORD 0xFFFF, 0xFFFF"

f += f"\n{name}_data_pixels:"

i = 0
while i < len(final_img):
    p1 = final_img[i]
    # do 0, i guess (cuz off)
    p2 = final_img[i + 1] if i + 1 < len(final_img) else 0
    
    f += f"\n.WORD 0x{p1:04X}, 0x{p2:04X}"
    i += 2

with open(f"{name}.aasm", "w", encoding="utf-8") as out_file:
    out_file.write(f + "\n")