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

notes = [Note(60, 1/8, None, False), Note(63, 1/4, None, False), Note(58, 1, None, False)]

N_WIDTH = 128;
N_HEIGHT = 128;

siggy = 4;

def master_render() -> pygame.Surface:
    surfo = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA);

    staff_line_spacing = 22
    staff_start_x = 50
    staff_end_x = WIDTH-staff_start_x
    staff_top_y = 150

    cur_note_x = staff_start_x + 128;

    staff_line_lut = []

    note_space = 64;

    for i in range(5):
        y = staff_top_y + (i * staff_line_spacing)
        pygame.draw.line(surfo, (0, 0, 0), (staff_start_x, y) , (staff_end_x, y), 2);
        staff_line_lut.append(y)

    # print(staff_line_lut);

    clef = 0 # highest clef (french violin) is +14 semitones but lowest (subbass) is -13; 0 is alto!)

    for note in notes:
        s = note_tex_lut[note.duration];
        diatonic_steps = round(clef * 7 / 12)

        offset = staff_line_spacing * (2.5 - diatonic_steps)

        semitonio = ((note.semitones - 60) * (staff_line_spacing * 0.5))

        clefo = ((clef) * (staff_line_spacing * 0.5))
        
        y_will_be = staff_line_lut[2] - semitonio + clefo;

        x_will_be = cur_note_x
        surfo.blit(s, (x_will_be - (N_WIDTH/2), y_will_be - (N_HEIGHT/2)));

        if y_will_be > staff_line_lut[4]: # the last line
            pygame.draw.line(surfo, (0, 0, 0), (x_will_be - 22, y_will_be), (x_will_be + 22, y_will_be), 2);

        cur_note_x += note_space;

    return surfo;

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    screen.fill((215, 215, 215))

    screen.blit(master_render(), (0, 0))

    pygame.display.flip()

pygame.quit()