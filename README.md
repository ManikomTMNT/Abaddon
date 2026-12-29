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

## How to run (for now):
**the project itself**: go here https://github.com/ManikomTMNT/Abaddon/releases and download the (linux) zip which has an appimage; or you can go to /abaddon and run "cargo run --release"

**the sprite editor**: Its in src/spriteedit.py. pygame & pygame-widgets needed.

**requirements**:
Sprite editor: pygame
Python img converter: pillow
\
\
(made without ai)