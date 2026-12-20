import pygame, cpu

screen = pygame.display.set_mode((960, 720))
pygame.display.set_caption('Abaddon')

running = True

# the thing will have a res of 480 x 360
virtual_width: int = 320;
virtual_height: int = 240;
pix: list[list[tuple]] = [[(0, 0, 0) for _ in range(virtual_width)] for _ in range(virtual_height)];

def pix_draw(display, x: int, y: int, color: tuple) -> int:
    x = x - 1
    y = y - 1 # no nasty 0 indexing
    if (x >= virtual_width or x < 0 or y >= virtual_height or y < 0):
        return 1;

    display[y][x] = color
    return 0;

def pix_rect(display, x: int, y: int, width: int, height: int, color: tuple):
    for j in range(y, y + height):
        for i in range(x, x + width):
            pix_draw(display, i, j, color)

def pix_fill(display, color:tuple):
    pix_rect(display, 1, 1, virtual_width, virtual_height, color)

# def render() -> None:
#     pygame.transform.scale(virtual_surface, (960, 720), screen)
# #     for y, vert in enumerate(pix):
# #         for x, color in enumerate(vert):
# #             # 0-64 over 255??
# #             scale = 255 / 31
# #
# #             pygame.draw.rect(
# #                 screen,
# #                 tuple(int(c * scale) for c in color),
# #                 (x * 3, y * 3, 3, 3)
# #             )
#     pygame.display.flip()

def render(f) -> None:
    frame = pygame.image.frombuffer(f, (virtual_width, virtual_height), "RGB")
    virtual_surface.blit(frame, (0, 0))
    pygame.transform.scale(virtual_surface, (960, 720), screen)
    pygame.display.flip()

virtual_surface = pygame.Surface((320, 240))

cpu = cpu.CPU(pix, virtual_surface)
cpu.load_abin("asm/main.abin")

clock = pygame.time.Clock()
CPU_HZ = 500_000

CYCLES_PER_FRAME = CPU_HZ // 60

BUTTONS = {
    pygame.K_UP:     1 << 0,
    pygame.K_DOWN:   1 << 1,
    pygame.K_LEFT:   1 << 2,
    pygame.K_RIGHT:  1 << 3,
    pygame.K_z:      1 << 4,
    pygame.K_x:      1 << 5,
    pygame.K_RETURN: 1 << 6,
    pygame.K_RSHIFT: 1 << 7,
}

def update_input(cpu):
    keys = pygame.key.get_pressed()

    state = 0

    for key, bit in BUTTONS.items():
        if keys[key]:
            state |= bit

    cpu.memory[0xFF00] = state #heres the map

FRAME_TICK_ADDR = 0xFF01

def update_frame_tick(cpu):
    cpu.memory[FRAME_TICK_ADDR] = (cpu.memory[FRAME_TICK_ADDR] + 1) & 0xFF


while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
    update_input(cpu)

    for _ in range(CYCLES_PER_FRAME):
        if cpu.halted:
            break
        cpu.step()

    render(cpu.fb_real)
    clock.tick(60)

    update_frame_tick(cpu);
