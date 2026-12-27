import pygame

pygame.init()

WIDTH, HEIGHT = 1200, 900
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Notato")

# texes
note_tex_lut = {
    1/32: pygame.image.load("thirtysecond.png").convert_alpha(),
    1/16: pygame.image.load("sixteenth.png").convert_alpha(),
    1/8: pygame.image.load("eighth.png").convert_alpha(),
    1/4: pygame.image.load("quarter.png").convert_alpha(),
    1/2: pygame.image.load("half.png").convert_alpha(),
    1: pygame.image.load("whole.png").convert_alpha(),
    2: pygame.image.load("2whole.png").convert_alpha(),
    4: pygame.image.load("4whole.png").convert_alpha(),
}
sharp_tex = pygame.image.load("sharp.png").convert_alpha()
flat_tex = pygame.image.load("flat.png").convert_alpha()


class Note:
    # semitones = 0 # max is 128! 60 is C4 (middle C)
    # duration = 1 #1 is whole
    # accidental = None # "sha" or "fla"
    # rest = False

    def __init__(self, semitones, duration, accidental, rest):
        self.semitones = max(0, min(127, semitones))
        self.duration = duration
        self.accidental = accidental
        self.rest = rest

notes = [
    # Twinkle Twinkle Little Star
    Note(60, 1/4, None, False),  # C4
    Note(58, 1/4, None, False),  # C4
    Note(67, 1/2, None, False),  # G4
    Note(65, 1/4, "sha", False),  # G4
    Note(56, 1/4, None, False),  # A4
    Note(69, 1/2, None, False),  # A4
    Note(67, 1/2, "fla", False),  # G4
]
N_WIDTH = 128;
N_HEIGHT = 128;

siggy = 4;

current_cursor_pos = 0;

def master_render() -> pygame.Surface:
    surfo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA);

    staff_line_spacing = 22
    staff_start_x = 50
    staff_end_x = WIDTH-staff_start_x
    staff_top_y = 150

    cur_note_x = staff_start_x + 128;
    c = cur_note_x

    staff_line_lut = []

    note_space = 64;

    for i in range(6):
        y = staff_top_y + (i * staff_line_spacing)
        pygame.draw.line(surfo, (0, 0, 0), (staff_start_x, y) , (staff_end_x, y), 2);
        staff_line_lut.append(y)

    clef = select_clef # highest clef is +15 semitones but lowestis -15

    accidento = 36

    get_semitonio = lambda smt: (smt - 60) * (staff_line_spacing * 0.5)
    get_clefo = lambda clef: clef * (staff_line_spacing * 0.5)
    get_stf = lambda semitonio, clefo: staff_line_lut[2] - semitonio + clefo + (staff_line_spacing / 2)

    for note in notes:
        s = note_tex_lut[note.duration];

        semitonio = get_semitonio(note.semitones)
        clefo = get_clefo(clef)
        
        y_will_be = get_stf(semitonio, clefo)

        x_will_be = cur_note_x
        surfo.blit(s, (x_will_be - (N_WIDTH/2), y_will_be - (N_HEIGHT/2)));

        if note.accidental == "sha":
            surfo.blit(sharp_tex, (x_will_be - (N_WIDTH/2) + accidento, y_will_be - (N_HEIGHT/2)));
            # cur_note_x += 16;
        elif note.accidental == "fla":
            surfo.blit(flat_tex, (x_will_be - (N_WIDTH/2) + accidento, y_will_be - (N_HEIGHT/2)));
            # cur_note_x += 16;

        if y_will_be > staff_line_lut[5] or y_will_be < staff_line_lut[0]: # the last line
            pygame.draw.line(surfo, (0, 0, 0), (x_will_be - 22, y_will_be), (x_will_be + 22, y_will_be), 2);

        cur_note_x += note_space;

    cursor_x = note_space * current_cursor_pos + c
    cursor_y = get_stf(get_semitonio(select_semitone), get_clefo(select_clef))

    pygame.draw.line(surfo, (255, 255, 0), (cursor_x, staff_line_lut[0]), (cursor_x, staff_line_lut[5]), 8)
    pygame.draw.circle(surfo, (255, 255, 0), (cursor_x, cursor_y), 10)

    return surfo;

select_semitone = 60
select_clef = 0

"""
clefs:
Ultraclef: +12
Violin clef: +8
Acute clef: +4
Semitonic clef: 0
Baritone clef: -4
Bass clef: -8
Grave clef: -12
"""

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RIGHT or event.key == pygame.K_l:
                current_cursor_pos += 1
            if event.key == pygame.K_LEFT or event.key == pygame.K_j:
                current_cursor_pos -= 1

            if event.key == pygame.K_UP or event.key == pygame.K_i:
                select_semitone += 1
            if event.key == pygame.K_DOWN or event.key == pygame.K_k:
                select_semitone -= 1

            if (event.key == pygame.K_UP or event.key == pygame.K_i) and (event.mod & pygame.KMOD_SHIFT):
                select_clef += 4;
            if (event.key == pygame.K_DOWN or event.key == pygame.K_k) and (event.mod & pygame.KMOD_SHIFT):
                select_clef -= 4

            # master note enter
            if event.key == pygame.K_SPACE and (event.mod & pygame.KMOD_SHIFT):
                notes.insert(current_cursor_pos, Note(select_semitone, 1/4, None, False))
            if event.key == pygame.K_SPACE:
                notes[current_cursor_pos] = Note(select_semitone, 1/4, None, False)


    screen.fill((215, 215, 215))

    screen.blit(master_render(), (0, 0))
    pygame.draw.rect(screen, (160, 160, 160), (0, HEIGHT-64, WIDTH, 64)) #status baar

    pygame.display.flip()

pygame.quit()