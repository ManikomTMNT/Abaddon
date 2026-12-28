import pygame

pygame.init()

WIDTH, HEIGHT = 1200, 900
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Notato")

def semitone_to_note(semitone: int, use_sharps: bool = True):
    sharps = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
    flats  = ["C", "Db", "D", "Eb", "E", "F", "Gb", "G", "Ab", "A", "Bb", "B"]
    
    notes = sharps if use_sharps else flats
    note_name = notes[semitone % 12]
    octave = (semitone // 12) - 1
    
    return f"{note_name}{octave}"

# texes
note_tex_lut = {
    1/64: pygame.transform.scale(pygame.image.load("sixtyfourth.png").convert_alpha(), (128, 128)),
    1/32: pygame.transform.scale(pygame.image.load("thirtysecond.png").convert_alpha(), (128, 128)),
    1/16: pygame.transform.scale(pygame.image.load("sixteenth.png").convert_alpha(), (128, 128)),
    1/8: pygame.transform.scale(pygame.image.load("eighth.png").convert_alpha(), (128, 128)),
    1/4: pygame.transform.scale(pygame.image.load("quarter.png").convert_alpha(), (128, 128)),
    1/2: pygame.transform.scale(pygame.image.load("half.png").convert_alpha(), (128, 128)),
    1: pygame.transform.scale(pygame.image.load("whole.png").convert_alpha(), (128, 128)),
    2: pygame.transform.scale(pygame.image.load("2whole.png").convert_alpha(), (128, 128)),
    4: pygame.transform.scale(pygame.image.load("4whole.png").convert_alpha(), (128, 128)),
}
sharp_tex = pygame.transform.scale(pygame.image.load("sharp.png").convert_alpha(), (128, 128))
flat_tex = pygame.transform.scale(pygame.image.load("flat.png").convert_alpha(), (128, 128))
alto_tex = pygame.transform.scale(pygame.image.load("alto.png").convert_alpha(), (128, 128))
baritone_tex = pygame.transform.scale(pygame.image.load("baritone.png").convert_alpha(), (128, 128))
bass_tex = pygame.transform.scale(pygame.image.load("bass.png").convert_alpha(), (128, 128))
subbass_tex = pygame.transform.scale(pygame.image.load("subbass.png").convert_alpha(), (128, 128))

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

def get_actual_semitone(note):
    if note.accidental == "sha":
        return min(127, note.semitones + 1)
    elif note.accidental == "fla":
        return max(0, note.semitones - 1)

    return note.semitones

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

def get_clef(semitone):
    if semitone <= 3:
        return alto_tex, 0
    elif semitone <= 6:
        return baritone_tex, -4
    elif semitone <= 9:
        return bass_tex, -7
    else:
        return subbass_tex, -10

SCROLL = -240;

def N():
    return Note(select_semitone, select_duration, select_accidental, False)

def master_render() -> pygame.Surface:
    surfo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA);

    staff_line_spacing = 22
    staff_start_x = 50
    staff_end_x = WIDTH-staff_start_x
    staff_top_y = 150

    cur_note_x = staff_start_x + 164;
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

    clef_tex, clef_offset = get_clef(select_clef)

    clef_y = (
        staff_line_lut[2]
        + (staff_line_spacing / 2)
        - 64
        + get_clefo(clef)
        + (staff_line_spacing / 2 * clef_offset)
    )

    surfo.blit(clef_tex, (staff_start_x, clef_y))

    for note in notes:
        s = note_tex_lut[note.duration];

        semitonio = get_semitonio(get_actual_semitone(note))
        clefo = get_clefo(clef)
        
        y_will_be = get_stf(semitonio, clefo)

        x_will_be = cur_note_x + SCROLL

        if (x_will_be > WIDTH):
            break;
        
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

    
    cursor_x = note_space * current_cursor_pos + c + SCROLL
    # TODO: make thi use actual semitoe
    cursor_y = get_stf(get_semitonio(get_actual_semitone(N())), get_clefo(select_clef))

    pygame.draw.line(surfo, (255, 255, 0), (cursor_x, staff_line_lut[0]), (cursor_x, staff_line_lut[5]), 8)
    pygame.draw.circle(surfo, (255, 255, 0), (cursor_x, cursor_y), 10)

    return surfo;

select_semitone = 60
select_clef = 0
select_duration = 1/4;
select_accidental = None;

font = pygame.font.Font(None, 24)


"""
clefs:
Ultraclef: +12
Violin clef: +8
Acute clef: +4
Semitonic clef: 0
Baritone clef: -4
Bass clef: -8
Grave clef: -12
9*4=36

Semitonic clef: C
Baritone clef: A#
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
            current_cursor_pos = max(current_cursor_pos, 0)

            if (event.key == pygame.K_UP or event.key == pygame.K_i) and (event.mod & pygame.KMOD_CTRL):
                select_clef += 1
            elif (event.key == pygame.K_DOWN or event.key == pygame.K_k) and (event.mod & pygame.KMOD_CTRL):
                select_clef -= 1
            elif (event.key == pygame.K_UP or event.key == pygame.K_i) and (event.mod & pygame.KMOD_SHIFT):
                select_duration *= 2
            elif (event.key == pygame.K_DOWN or event.key == pygame.K_k) and (event.mod & pygame.KMOD_SHIFT):
                select_duration /= 2
            elif event.key == pygame.K_UP or event.key == pygame.K_i:
                select_semitone += 1
            elif event.key == pygame.K_DOWN or event.key == pygame.K_k:
                select_semitone -= 1


            # master note enter
            if event.key == pygame.K_SPACE and (event.mod & pygame.KMOD_SHIFT):
                notes.insert(current_cursor_pos, N())
            elif event.key == pygame.K_SPACE:
                if current_cursor_pos >= 0 and current_cursor_pos < len(notes):
                    notes[current_cursor_pos] = N()
                else:
                    notes.insert(current_cursor_pos, N())

            # delete
            elif event.key == pygame.K_q:
                if current_cursor_pos >= 0 and current_cursor_pos < len(notes):
                    notes.pop(current_cursor_pos)


            if event.key == pygame.K_s:
                select_accidental = "sha"

            elif event.key == pygame.K_f:
                select_accidental = "fla"

            elif event.key == pygame.K_n:
                select_accidental = None


    screen.fill((215, 215, 215))

    screen.blit(master_render(), (0, 0))

    pygame.draw.rect(screen, (160, 160, 160), (0, HEIGHT-64, WIDTH, 64)) #status baar

    yian = HEIGHT-48
    text1 = font.render(
        "Semitones: " + str(get_actual_semitone(N())) +
        f" ({semitone_to_note(get_actual_semitone(N()))})",
        True, (255, 255, 255)
    )
    screen.blit(text1, (24, yian))

    text1 = font.render("Duration: " + str(select_duration), True, (255, 255, 255));
    screen.blit(text1, (210, yian))

    pygame.display.flip()

pygame.quit()