import pygame
import pygame_widgets
from pygame_widgets.button import Button
from pygame_widgets.slider import Slider

pygame.init()
WIN_W, WIN_H = 760, 520
win = pygame.display.set_mode((WIN_W, WIN_H))
pygame.display.set_caption("Abaddon Sprite Editor")

DEFAULT_COLOR = (0, 31, 0)
MAX_W, MAX_H = 64, 64
grid_w, grid_h = 16, 16
grid = [[DEFAULT_COLOR for _ in range(MAX_W)] for _ in range(MAX_H)]
drawing = False
erase_mode = False

r_slider = Slider(win, 430, 50, 240, 16, min=0, max=31, step=1, initial=0)
g_slider = Slider(win, 430, 95, 240, 16, min=0, max=31, step=1, initial=31)
b_slider = Slider(win, 430, 140, 240, 16, min=0, max=31, step=1, initial=0)
w_slider = Slider(win, 430, 220, 240, 16, min=1, max=MAX_W, step=1, initial=grid_w)
h_slider = Slider(win, 430, 265, 240, 16, min=1, max=MAX_H, step=1, initial=grid_h)

def rgb5_to_255(rgb):
    return tuple(round(c * 255 / 31) for c in rgb)

def build_words():
    # packs to 16 bit (2 pix per word)
    words = [(grid_w, grid_h)]

    pixels = []

    for y in range(grid_h):
        for x in range(grid_w):
            r, g, b = grid[y][x]

            pixel = (r << 10) | (g << 5) | b
            pixels.append(pixel)

    for i in range(0, len(pixels), 2):
        hi = pixels[i]
        lo = pixels[i + 1] if i + 1 < len(pixels) else 0
        words.append((hi, lo))

    return words

def build_palette_and_indices():
    palette = [DEFAULT_COLOR]  # 0 = transparent
    color_to_idx = {DEFAULT_COLOR: 0}
    indices = []

    for y in range(grid_h):
        for x in range(grid_w):
            rgb = grid[y][x]
            if rgb not in color_to_idx:
                if len(palette) >= 256:
                    raise ValueError("Sprite exceeds 256 palette colors")
                color_to_idx[rgb] = len(palette)
                palette.append(rgb)
            indices.append(color_to_idx[rgb])

    return palette, indices

def export_words_aasm(path="sprite.aasm", label="sprite_data"):
    palette, indices = build_palette_and_indices()
    lines = [
        f"{label}:",
        f"    # width={grid_w}, height={grid_h}, palette_len={len(palette)} (0=alpha)",
        f"    .WORD 0x{grid_w:04X}, 0x{grid_h:04X}",
        f"    .WORD 0x{len(palette):04X}, 0x0000",
        f"{label}_palette:",
    ]

    for i, (r, g, b) in enumerate(palette):
        lines.append(f"    # idx {i}")
        lines.append(f"    .WORD 0x{r:04X}, 0x{g:04X}")
        lines.append(f"    .WORD 0x{b:04X}, 0x0000")
        lines.append("    .WORD 0xFFFF, 0xFFFF")

    lines.append(f"{label}_pixels:")
    for i in range(0, len(indices), 2):
        hi = indices[i]
        lo = indices[i + 1] if i + 1 < len(indices) else 0
        lines.append(f"    .WORD 0x{hi:04X}, 0x{lo:04X}")

    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")

def export_bin_maybe(path="sprite.bin"):
    # smhth
    words = build_words()
    raw = bytearray()
    for hi, lo in words:
        raw += hi.to_bytes(2, "big") + lo.to_bytes(2, "big")
    with open(path, "wb") as f:
        f.write(raw)

def clear_sprite():
    for y in range(MAX_H):
        for x in range(MAX_W):
            grid[y][x] = DEFAULT_COLOR

export_btn = Button( win, 430, 380, 145, 45, text="Emit .WORD", fontSize=22, radius=8, onClick=lambda: export_words_aasm())
clear_btn = Button( win, 590, 380, 125, 45, text="Clear", fontSize=22, radius=8, onClick=clear_sprite)

font = pygame.font.SysFont(None, 22)
CANVAS_X, CANVAS_Y, CANVAS_SIZE = 30, 40, 384

run = True
while run:
    events = pygame.event.get()
    for event in events:
        if event.type == pygame.QUIT:
            run = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
            drawing = True
            erase_mode = (event.button == 3)
        elif event.type == pygame.MOUSEBUTTONUP and event.button in (1, 3):
            drawing = False

    grid_w = int(w_slider.getValue())
    grid_h = int(h_slider.getValue())
    cur_color = (int(r_slider.getValue()), int(g_slider.getValue()), int(b_slider.getValue()))

    if drawing:
        mx, my = pygame.mouse.get_pos()
        cell_w = CANVAS_SIZE / grid_w
        cell_h = CANVAS_SIZE / grid_h

        gx = int((mx - CANVAS_X) // cell_w)
        gy = int((my - CANVAS_Y) // cell_h)

        if 0 <= gx < grid_w and 0 <= gy < grid_h:
            if erase_mode:
                grid[gy][gx] = DEFAULT_COLOR
            else:
                grid[gy][gx] = cur_color

    win.fill((30, 30, 36))

    # cells
    cell_w = CANVAS_SIZE / grid_w
    cell_h = CANVAS_SIZE / grid_h
    for y in range(grid_h):
        for x in range(grid_w):
            rect = pygame.Rect(CANVAS_X + x * cell_w, CANVAS_Y + y * cell_h, cell_w + 0.5, cell_h + 0.5, )
            pygame.draw.rect(win, rgb5_to_255(grid[y][x]), rect)
            pygame.draw.rect(win, (65, 65, 75), rect, 1)

    # swarch n stuff
    pygame.draw.rect(win, rgb5_to_255(cur_color), (430, 320, 60, 40))
    pygame.draw.rect(win, (220, 220, 220), (430, 320, 60, 40), 2)
    for text, pos in [("R", (430, 28)), ("G", (430, 73)), ("B", (430, 118)), ("Width", (430, 198)), ("Height", (430, 243))]:
        win.blit(font.render(text, True, (220, 220, 220)), pos)

    pygame_widgets.update(events)
    pygame.display.update()

pygame.quit()
