# Abaddon
<img src="shit.png" alt="Ab" width="500">

A custom 16-bit virtual machine implemented in Rust

NOTE: Controls are IJKL not arrow keys (for now)

## Architecture & Specs

* **CPU:** 16-bit processor with 16 registers, and a stack and a big endian memory
* **Memory Map:**
  * `0x0000`-`0x7FFF`: Program code & static data
  * `0x8000`-`0xBFFF`: Game RAM/General RAM/whatever
  * `0xC000`-`0xDFFF`: system variables
  * `0xE000`-`0xFEFF`: stack
  * `0xFF00`-`0xFFFF`: I/O stuff (memory mapped!)
* **Graphics:** 320x240 display  with double buffering and 5-bit per channel color.
* **Instruction size:** 32 bits (4 bytes)
* **CPU speed:** 12MHz (subject to change)
* **Memory Amount** 65536 bytes (the max as far as i know cuz its 16 bit)\

## How to Run (for now)

* **VM:** Download from [Releases](https://github.com/ManikomTMNT/Abaddon/releases) (includes a linux appimage, Windows build coming later someday), or run ./run.sh
* **Sprite editor (`AbSprEdit`):** `abspredit/spriteedit.py` (ill prob get rid of this soon)
* **Image converter (`ABImgCon`):** `abimgcon/imgcon.py`
* **"Notation" tool (`Notato`):** `notato/notato.py`
* **Assembler tool (`AASM`):** `aasm/asm.py`
* **High(er) level assembler (`AHLA`):** `ahla/ahla.py`

**requirements**:
AbSprEdit: pygame, pygame-widgets\
ABImgCon: pillow\
Notato: pyfluidsynth, pygame, fluidsynth\
\
\
(made without ai)