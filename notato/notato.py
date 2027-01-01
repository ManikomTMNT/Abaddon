import pygame, fluidsynth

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
sharp_tex = pygame.transform.scale(pygame.image.load("sharp.png").convert_alpha(), (160, 160))
flat_tex = pygame.transform.scale(pygame.image.load("flat.png").convert_alpha(), (160, 160))

alto_tex = pygame.transform.scale(pygame.image.load("alto.png").convert_alpha(), (160, 160))
bass_tex = pygame.transform.scale(pygame.image.load("bass.png").convert_alpha(), (160, 160))
treble_tex = pygame.transform.scale(pygame.image.load("treble.png").convert_alpha(), (160, 160))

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


CLEFS = [
    {"name": "Ultrasound Clef",  "offset":  9, "offsetimg":  3, "tex": treble_tex},
    {"name": "French Violin Clef",  "offset":  7, "offsetimg":  1, "tex": treble_tex},
    {"name": "Treble Clef",       "offset":  5, "offsetimg":  -1, "tex": treble_tex},
    {"name": "Soprano Clef",       "offset":  3, "offsetimg":  3, "tex": alto_tex},
    {"name": "Mezzo-Soprano Clef", "offset":  1, "offsetimg":  1, "tex": alto_tex},
    {"name": "Alto Clef",          "offset":  -1, "offsetimg":  -1, "tex": alto_tex},
    {"name": "Tenor Clef",         "offset": -3, "offsetimg":  -3, "tex": alto_tex},
    {"name": "Baritone Clef",      "offset": -5, "offsetimg":  1, "tex": bass_tex},
    {"name": "Bass Clef",      "offset": -7, "offsetimg":  -1, "tex": bass_tex},
    {"name": "Subbass Clef",      "offset": -9, "offsetimg":  -3, "tex": bass_tex},
    {"name": "Contrabass Clef",      "offset": -11, "offsetimg":  -5, "tex": bass_tex},
]

notes = [
    Note(60, 1/4, None, False),  # C4
    Note(58, 1/4, None, False),  # C4
]
N_WIDTH = 128;
N_HEIGHT = 128;

siggy = 4;

current_cursor_pos = 0;

SCROLL = 0;

fs = fluidsynth.Synth()
fs.start()

NOTE_OFF_EVENT = pygame.USEREVENT + 1

fluidsf = fs.sfload("defaultsf.sf2")
fs.program_select(0, fluidsf, 0, 0) #puiano

def preview_note(note: Note, bpm: int = 120):
    global last_preview_pitch
    
    # stop a prv note
    if last_preview_pitch is not None:
        fs.noteoff(0, last_preview_pitch)
        last_preview_pitch = None

    if note.rest:
        return

    pitch = get_actual_semitone(note)
    fs.noteon(0, pitch, 100)
    last_preview_pitch = pitch

    # note dur!
    whole_note_ms = (60 / bpm) * 4 * 1000
    duration_ms = int(note.duration * whole_note_ms)
    
    # do note off someday
    pygame.time.set_timer(NOTE_OFF_EVENT, duration_ms, loops=1)

last_preview_pitch = None

PLAY_BPM = 160
PLAY_NOTE_OFF_EVENT = pygame.USEREVENT + 2

playing = False
play_index = 0
play_pitch = None
play_next_ms = 0

def stop_playback():
    global playing, play_index, play_pitch, play_next_ms
    playing = False
    play_index = 0
    play_next_ms = 0
    pygame.time.set_timer(PLAY_NOTE_OFF_EVENT, 0)
    if play_pitch is not None:
        fs.noteoff(0, play_pitch)
        play_pitch = None

def start_playback(start_idx: int = 0):
    global playing, play_index, play_pitch, play_next_ms
    if not notes:
        return
    stop_playback()
    # silence singular norte prevs
    if last_preview_pitch is not None:
        fs.noteoff(0, last_preview_pitch)
        pygame.time.set_timer(NOTE_OFF_EVENT, 0)
    playing = True
    play_index = max(0, min(start_idx, len(notes) - 1))
    play_pitch = None
    play_next_ms = pygame.time.get_ticks()

def update_playback(now_ms: int):
    global playing, play_index, play_pitch, play_next_ms, current_cursor_pos
    if not playing:
        return
    if now_ms < play_next_ms:
        return

    if play_index >= len(notes):
        stop_playback()
        return

    note = notes[play_index]
    current_cursor_pos = play_index

    whole_note_ms = (60 / PLAY_BPM) * 4 * 1000
    dur_ms = max(10, int(note.duration * whole_note_ms))
    gate_ms = max(10, int(dur_ms * 0.9))  # tiny gap so , uh, no overlap?

    if not note.rest:
        pitch = get_actual_semitone(note)
        fs.noteon(0, pitch, 100)
        play_pitch = pitch
        pygame.time.set_timer(PLAY_NOTE_OFF_EVENT, gate_ms, loops=1)
    else:
        play_pitch = None

    play_index += 1
    play_next_ms = now_ms + dur_ms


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

    note_space = 96;

    for i in range(7):
        y = staff_top_y + (i * staff_line_spacing)
        pygame.draw.line(surfo, (0, 0, 0), (staff_start_x, y) , (staff_end_x, y), 2);
        staff_line_lut.append(y)


    current_clef = CLEFS[select_clef_idx]
    clef = current_clef["offset"]
    clef_tex = current_clef["tex"]

    accidento = 36

    get_semitonio = lambda smt: (smt - 60) * (staff_line_spacing * 0.5)
    get_clefo = lambda clef: clef * (staff_line_spacing * 0.5)
    get_stf = lambda semitonio, clefo: staff_line_lut[3] - semitonio + clefo + (staff_line_spacing / 2)

    clef_y = (
        staff_line_lut[3]
        + (staff_line_spacing / 2)
        - (160/2)
        + get_clefo(current_clef["offsetimg"])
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

        if y_will_be > staff_line_lut[6] or y_will_be < staff_line_lut[0]: # the last line
            pygame.draw.line(surfo, (0, 0, 0), (x_will_be - 22, y_will_be), (x_will_be + 22, y_will_be), 2);

        cur_note_x += note_space;

    
    cursor_x = note_space * current_cursor_pos + c + SCROLL
    # TODO: make thi use actual semitoe
    cursor_y = get_stf(get_semitonio(get_actual_semitone(N())), get_clefo(clef))

    pygame.draw.line(surfo, (255, 255, 0), (cursor_x, staff_line_lut[0]), (cursor_x, staff_line_lut[6]), 8)
    pygame.draw.circle(surfo, (255, 255, 0), (cursor_x, cursor_y), 10)

    return surfo;

select_semitone = 60
select_clef_idx = 5 #default to center clef
select_duration = 1/4;
select_accidental = None;

font = pygame.font.Font(None, 24)

pygame.key.set_repeat(250, 55)

running = True
while running:
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

        if event.type == NOTE_OFF_EVENT:
            if last_preview_pitch is not None:
                fs.noteoff(0, last_preview_pitch)
                last_preview_pitch = None

        if event.type == PLAY_NOTE_OFF_EVENT:
            if play_pitch is not None:
                fs.noteoff(0, play_pitch)
                play_pitch = None
                
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_RIGHT or event.key == pygame.K_l and (event.mod & pygame.KMOD_SHIFT):
                SCROLL += 50
            elif event.key == pygame.K_LEFT or event.key == pygame.K_j and (event.mod & pygame.KMOD_SHIFT):
                SCROLL -= 50
            elif event.key == pygame.K_RIGHT or event.key == pygame.K_l:
                current_cursor_pos += 1
            elif event.key == pygame.K_LEFT or event.key == pygame.K_j:
                current_cursor_pos -= 1
            current_cursor_pos = max(current_cursor_pos, 0)

            if (event.key == pygame.K_UP or event.key == pygame.K_i) and (event.mod & pygame.KMOD_CTRL):
                select_clef_idx = (select_clef_idx - 1) % len(CLEFS)
            elif (event.key == pygame.K_DOWN or event.key == pygame.K_k) and (event.mod & pygame.KMOD_CTRL):
                select_clef_idx = (select_clef_idx + 1) % len(CLEFS)
            elif (event.key == pygame.K_UP or event.key == pygame.K_i) and (event.mod & pygame.KMOD_SHIFT):
                select_duration *= 2
            elif (event.key == pygame.K_DOWN or event.key == pygame.K_k) and (event.mod & pygame.KMOD_SHIFT):
                select_duration /= 2
            elif event.key == pygame.K_UP or event.key == pygame.K_i:
                select_semitone += 1
            elif event.key == pygame.K_DOWN or event.key == pygame.K_k:
                select_semitone -= 1

            if event.key == pygame.K_p:# PLAY
                if playing:
                    stop_playback()
                else:
                    start_playback(current_cursor_pos)
            elif event.key == pygame.K_ESCAPE and playing:
                stop_playback()

            # master note enter
            if event.key == pygame.K_SPACE and (event.mod & pygame.KMOD_SHIFT):
                newnote = N()
                notes.insert(current_cursor_pos, newnote)
                preview_note(newnote)
            elif event.key == pygame.K_SPACE:
                newnote = N()
                if current_cursor_pos >= 0 and current_cursor_pos < len(notes):
                    notes[current_cursor_pos] = newnote
                else:
                    notes.insert(current_cursor_pos, N())
                preview_note(newnote)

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

    update_playback(pygame.time.get_ticks())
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

    clef_info = f"Clef ({select_clef_idx + 1}/{len(CLEFS)}): {CLEFS[select_clef_idx]['name']}"
    text1 = font.render(clef_info, True, (255, 255, 255))
    screen.blit(text1, (430, yian))

    pygame.display.flip()

fs.delete()
stop_playback()
pygame.quit()